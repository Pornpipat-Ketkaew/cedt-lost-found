"""Claims: "this is mine" (on FOUND posts) or "I found it" (on LOST posts).

Flow:  someone sends a claim  ->  the poster approves or rejects it.
Approving closes the post as returned, rejects the other pending claims,
and lets the two people see each other's contact details.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from models import Claim, Post, User
from routers.posts import get_post_or_404, require_owner, to_detail
from schemas import ClaimCreate, ClaimForPoster, ClaimOut, Contact, MyClaim, PostDetail
from security import get_current_user, get_verified_user
from storage import delete_image, read_image, save_image

router = APIRouter(tags=["claims"])


def get_claim_or_404(db: Session, claim_id: int) -> Claim:
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise HTTPException(404, "Claim not found")
    return claim


def for_poster(claim: Claim) -> ClaimForPoster:
    data = ClaimOut.model_validate(claim).model_dump()
    return ClaimForPoster(**data, claimer_contact=Contact.model_validate(claim.claimer))


def for_claimer(claim: Claim) -> MyClaim:
    data = ClaimOut.model_validate(claim).model_dump()
    contact = Contact.model_validate(claim.post.author) if claim.status == "approved" else None
    return MyClaim(**data, post=claim.post, poster_contact=contact)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------- Sending a claim ----------

@router.post("/posts/{post_id}/claims", response_model=ClaimOut, status_code=status.HTTP_201_CREATED)
def create_claim(
    post_id: int, data: ClaimCreate, user: User = Depends(get_verified_user), db: Session = Depends(get_db)
):
    post = get_post_or_404(db, post_id)
    if post.user_id == user.id:
        raise HTTPException(400, "You can't claim your own post")
    if post.status == "returned":
        raise HTTPException(409, "This item has already been returned")

    claim = Claim(post_id=post.id, claimer_id=user.id, message=data.message)
    db.add(claim)
    try:
        db.commit()
    except IntegrityError:
        # The database's unique rule (one claim per person per post) caught a duplicate.
        db.rollback()
        raise HTTPException(409, "You have already sent a claim for this post") from None
    db.refresh(claim)
    return claim


@router.post("/claims/{claim_id}/photo", response_model=ClaimOut)
def upload_proof_photo(
    claim_id: int,
    photo: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    claim = get_claim_or_404(db, claim_id)
    if claim.claimer_id != user.id:
        raise HTTPException(403, "This is not your claim")
    if claim.status != "pending":
        raise HTTPException(409, "This claim has already been decided")
    delete_image(db, claim.proof_photo)
    claim.proof_photo = save_image(db, photo, "proofs")
    db.commit()
    db.refresh(claim)
    return claim


@router.get("/claims/{claim_id}/photo", response_class=Response)
def read_proof_photo(claim_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Proof photos are private: only the claimer, the poster and staff can open them."""
    claim = get_claim_or_404(db, claim_id)
    allowed = user.id in (claim.claimer_id, claim.post.user_id) or user.is_staff
    if not allowed:
        raise HTTPException(403, "You can't view this photo")
    if not claim.proof_photo:
        raise HTTPException(404, "This claim has no photo")
    data = read_image(db, claim.proof_photo)
    if data is None:
        raise HTTPException(404, "This claim has no photo")
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


@router.delete("/claims/{claim_id}", status_code=status.HTTP_204_NO_CONTENT)
def withdraw_claim(claim_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    claim = get_claim_or_404(db, claim_id)
    if claim.claimer_id != user.id:
        raise HTTPException(403, "This is not your claim")
    if claim.status != "pending":
        raise HTTPException(409, "Only pending claims can be withdrawn")
    delete_image(db, claim.proof_photo)
    db.delete(claim)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Deciding (the poster) ----------

@router.get("/posts/{post_id}/claims", response_model=list[ClaimForPoster])
def list_claims(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = get_post_or_404(db, post_id)
    require_owner(post, user, allow_staff=True)
    claims = db.scalars(
        select(Claim).where(Claim.post_id == post.id).order_by(Claim.created_at, Claim.id)
    ).all()
    return [for_poster(claim) for claim in claims]


def _decide(db: Session, claim_id: int, user: User) -> tuple[Claim, Post]:
    claim = get_claim_or_404(db, claim_id)
    # Lock the post row: if the poster double-clicks "approve" on two claims at
    # once, the second request waits here and then sees the post is closed.
    post = get_post_or_404(db, claim.post_id, lock=True)
    require_owner(post, user)
    db.refresh(claim)
    if claim.status != "pending":
        raise HTTPException(409, "This claim has already been decided")
    return claim, post


@router.post("/claims/{claim_id}/approve", response_model=ClaimForPoster)
def approve_claim(claim_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    claim, post = _decide(db, claim_id, user)
    if post.status == "returned":
        raise HTTPException(409, "This item has already been returned")

    now = _now()
    claim.status, claim.decided_at = "approved", now
    post.status, post.returned_at = "returned", now
    for other in post.claims:
        if other.id != claim.id and other.status == "pending":
            other.status, other.decided_at = "rejected", now
    db.commit()  # all of the above is saved together, or not at all
    db.refresh(claim)
    return for_poster(claim)


@router.post("/claims/{claim_id}/reject", response_model=ClaimForPoster)
def reject_claim(claim_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    claim, _post = _decide(db, claim_id, user)
    claim.status, claim.decided_at = "rejected", _now()
    db.commit()
    db.refresh(claim)
    return for_poster(claim)


# ---------- Your own stuff ----------

me_router = APIRouter(prefix="/me", tags=["me"])


@me_router.get("/posts", response_model=list[PostDetail])
def my_posts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    posts = db.scalars(
        select(Post).where(Post.user_id == user.id).order_by(Post.created_at.desc(), Post.id.desc())
    ).all()
    return [to_detail(db, post, user) for post in posts]


@me_router.get("/claims", response_model=list[MyClaim])
def my_claims(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    claims = db.scalars(
        select(Claim).where(Claim.claimer_id == user.id).order_by(Claim.created_at.desc(), Claim.id.desc())
    ).all()
    return [for_claimer(claim) for claim in claims]
