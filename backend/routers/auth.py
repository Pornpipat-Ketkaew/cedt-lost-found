"""Sign up, log in, and your own profile."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

import config
from database import get_db
from models import Claim, Post, User
from schemas import Token, UserCreate, UserMe, UserUpdate
from storage import delete_image
from security import authenticate, create_access_token, get_current_user, hash_password

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_for(user: User) -> Token:
    return Token(access_token=create_access_token(user.id), user=UserMe.model_validate(user))


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    email = data.email.lower()
    domain = email.rsplit("@", 1)[1]
    if config.ALLOWED_EMAIL_DOMAINS and domain not in config.ALLOWED_EMAIL_DOMAINS:
        allowed = ", ".join(sorted(config.ALLOWED_EMAIL_DOMAINS))
        raise HTTPException(400, f"Please use your university email ({allowed})")

    taken = db.scalar(
        select(User).where(
            or_(User.email == email, User.student_id == data.student_id)
            if data.student_id
            else User.email == email
        )
    )
    if taken:
        field = "email" if taken.email == email else "student ID"
        raise HTTPException(409, f"An account with this {field} already exists")

    user = User(
        name=data.name,
        email=email,
        student_id=data.student_id,
        discord=data.discord,
        password_hash=hash_password(data.password),
        role="staff" if email in config.STAFF_EMAILS else "student",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_for(user)


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Log in with your email (in the 'username' box) and password."""
    user = authenticate(db, form.username, form.password)
    if user is None:
        # Same message for "no such email" and "wrong password", on purpose.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Keep the role in step with STAFF_EMAILS, so adding (or removing) a TA
    # in the settings takes effect at their next login.
    role = "staff" if user.email in config.STAFF_EMAILS else "student"
    if user.role != role:
        user.role = role
        db.commit()
        db.refresh(user)
    return _token_for(user)


@router.get("/me", response_model=UserMe)
def read_me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserMe)
def update_me(data: UserUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    for field, value in data.model_dump(exclude_unset=True).items():
        if field == "name" and not value:
            continue
        setattr(user, field, value or None)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete your account and everything you posted (PDPA: right to erasure)."""
    for post in db.scalars(select(Post).where(Post.user_id == user.id)).all():
        for key in [post.photo, *(claim.proof_photo for claim in post.claims)]:
            delete_image(db, key)
        db.delete(post)  # also deletes the claims on it
    for claim in db.scalars(select(Claim).where(Claim.claimer_id == user.id)).all():
        delete_image(db, claim.proof_photo)
        db.delete(claim)
    db.delete(user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
