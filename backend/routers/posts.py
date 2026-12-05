"""Lost and found posts: browse, search, create, edit, photo, mark returned."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from database import get_db
from models import Claim, Post, User
from schemas import Category, PostCreate, PostDetail, PostPage, PostType, PostUpdate
from security import get_current_user, get_optional_user
from storage import delete_image, save_image

router = APIRouter(prefix="/posts", tags=["posts"])


# ---------- Helpers (also used by other routers) ----------

def get_post_or_404(db: Session, post_id: int, *, lock: bool = False) -> Post:
    query = select(Post).where(Post.id == post_id)
    if lock:
        # Lock this row until we commit, so two requests can't change it at the same time.
        query = query.with_for_update(of=Post)
    post = db.scalar(query)
    if post is None:
        raise HTTPException(404, "Post not found")
    return post


def require_owner(post: Post, user: User, *, allow_staff: bool = False) -> None:
    if post.user_id == user.id or (allow_staff and user.is_staff):
        return
    raise HTTPException(403, "Only the person who posted this can do that")


def to_detail(db: Session, post: Post, viewer: User | None) -> PostDetail:
    """Build the single-post view. The secret detail is shown ONLY to the poster."""
    is_owner = viewer is not None and viewer.id == post.user_id
    detail = PostDetail.model_validate(post)
    detail.is_owner = is_owner
    detail.secret_detail = post.secret_detail if is_owner else None
    if is_owner or (viewer is not None and viewer.is_staff):
        detail.claim_count = db.scalar(
            select(func.count()).select_from(Claim).where(Claim.post_id == post.id)
        )
    return detail


def _escape_like(text: str) -> str:
    """Make % and _ in the user's search mean themselves, not wildcards."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# ---------- Routes ----------

@router.get("", response_model=PostPage)
def list_posts(
    q: str | None = Query(None, max_length=100, description="Words to search for"),
    type: PostType | None = None,
    category: Category | None = None,
    status: str = Query("open", pattern="^(open|returned|all)$"),
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Browse and search posts, newest first."""
    filters = []
    if status != "all":
        filters.append(Post.status == status)
    if type:
        filters.append(Post.type == type)
    if category:
        filters.append(Post.category == category)
    # Every word must appear somewhere: "black wallet" finds "Black leather wallet".
    for word in (q or "").split()[:8]:
        pattern = f"%{_escape_like(word)}%"
        filters.append(
            or_(
                Post.title.ilike(pattern, escape="\\"),
                Post.detail.ilike(pattern, escape="\\"),
                Post.place.ilike(pattern, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(Post).where(*filters))
    items = db.scalars(
        select(Post)
        .where(*filters)
        .order_by(Post.created_at.desc(), Post.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return PostPage(items=items, total=total, limit=limit, offset=offset)


@router.post("", response_model=PostDetail, status_code=status.HTTP_201_CREATED)
def create_post(data: PostCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = Post(**data.model_dump(), user_id=user.id)
    db.add(post)
    db.commit()
    db.refresh(post)
    return to_detail(db, post, user)


@router.get("/{post_id}", response_model=PostDetail)
def get_post(post_id: int, viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    return to_detail(db, get_post_or_404(db, post_id), viewer)


@router.patch("/{post_id}", response_model=PostDetail)
def update_post(
    post_id: int, data: PostUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    post = get_post_or_404(db, post_id)
    require_owner(post, user)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("secret_detail") and post.type == "LOST":
        raise HTTPException(422, "Only FOUND posts can have a secret detail")
    for field, value in changes.items():
        if field in ("pickup_point", "secret_detail"):
            setattr(post, field, value or None)  # optional fields: empty clears them
        elif value is not None:
            setattr(post, field, value)  # required fields can't be emptied
    db.commit()
    db.refresh(post)
    return to_detail(db, post, user)


@router.post("/{post_id}/photo", response_model=PostDetail)
def upload_post_photo(
    post_id: int,
    photo: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = get_post_or_404(db, post_id)
    require_owner(post, user)
    old_photo = post.photo
    post.photo = save_image(photo, "posts")
    db.commit()
    delete_image(old_photo)
    db.refresh(post)
    return to_detail(db, post, user)


@router.patch("/{post_id}/returned", response_model=PostDetail)
def mark_returned(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The item is back with its owner. Staff can also close posts."""
    post = get_post_or_404(db, post_id, lock=True)
    require_owner(post, user, allow_staff=True)
    if post.status != "returned":
        post.status = "returned"
        post.returned_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(post)
    return to_detail(db, post, user)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = get_post_or_404(db, post_id)
    require_owner(post, user, allow_staff=True)
    files = [post.photo, *(claim.proof_photo for claim in post.claims)]
    db.delete(post)
    db.commit()
    for path in files:
        delete_image(path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

