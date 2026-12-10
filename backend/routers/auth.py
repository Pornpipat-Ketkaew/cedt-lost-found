"""Sign up, log in, verify your email, and your own profile."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

import config
from database import get_db
from models import Claim, Post, User
import mailer
from ratelimit import FAILED_LOGINS_PER_ACCOUNT, FAILED_LOGINS_PER_IP, SIGNUPS_PER_IP, WINDOW, client_ip, limiter
from schemas import Token, UserCreate, UserMe, UserUpdate, VerifyCode
from storage import delete_image
from security import authenticate, create_access_token, get_current_user, hash_password, role_for

router = APIRouter(prefix="/auth", tags=["auth"])


CODE_LIFETIME = timedelta(minutes=15)
RESEND_COOLDOWN = timedelta(seconds=60)
MAX_CODE_ATTEMPTS = 5


def _token_for(user: User) -> Token:
    return Token(access_token=create_access_token(user.id), user=UserMe.model_validate(user))


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(moment: datetime | None) -> datetime | None:
    """SQLite gives back times without a timezone; treat them as UTC."""
    if moment is not None and moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment


def _hash_code(user: User, code: str) -> str:
    # Keyed with the user id so the same code for two users gives different hashes.
    return hashlib.sha256(f"{user.id}:{code}".encode()).hexdigest()


def _send_new_code(user: User, db: Session) -> None:
    code = f"{secrets.randbelow(1_000_000):06d}"
    user.verify_code_hash = _hash_code(user, code)
    user.verify_code_expires = _now() + CODE_LIFETIME
    user.verify_code_sent_at = _now()
    user.verify_attempts = 0
    db.commit()
    try:
        mailer.send_code(user.email, user.name, code)
    except mailer.EmailError:
        raise HTTPException(503, "We couldn't send the email. Please try again in a few minutes.") from None


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, request: Request, db: Session = Depends(get_db)):
    ip_key = f"signup:ip:{client_ip(request)}"
    limiter.check(ip_key, SIGNUPS_PER_IP, WINDOW)
    limiter.hit(ip_key)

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
        role="student",  # staff only after the email is verified, see role_for()
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    if config.EMAIL_VERIFICATION:
        _send_new_code(user, db)
    return _token_for(user)


@router.post("/login", response_model=Token)
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Log in with your email (in the 'username' box) and password."""
    account_key = f"login:account:{form.username.strip().lower()}"
    ip_key = f"login:ip:{client_ip(request)}"
    limiter.check(account_key, FAILED_LOGINS_PER_ACCOUNT, WINDOW)
    limiter.check(ip_key, FAILED_LOGINS_PER_IP, WINDOW)

    user = authenticate(db, form.username, form.password)
    if user is None:
        limiter.hit(account_key)
        limiter.hit(ip_key)
        # Same message for "no such email" and "wrong password", on purpose.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Keep the role in step with STAFF_EMAILS, so adding (or removing) a TA
    # in the settings takes effect at their next login.
    limiter.clear(account_key)
    role = role_for(user)
    if user.role != role:
        user.role = role
        db.commit()
        db.refresh(user)
    return _token_for(user)


@router.post("/verify/send", status_code=status.HTTP_204_NO_CONTENT)
def send_verification_code(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Email a new 6-digit code (at most one per minute)."""
    if not config.EMAIL_VERIFICATION:
        raise HTTPException(400, "Email verification is not turned on for this server")
    if user.email_verified:
        raise HTTPException(409, "Your email is already verified")
    sent_at = _aware(user.verify_code_sent_at)
    if sent_at and _now() - sent_at < RESEND_COOLDOWN:
        wait = int((RESEND_COOLDOWN - (_now() - sent_at)).total_seconds()) + 1
        raise HTTPException(429, f"Please wait {wait} seconds before asking for another code",
                            headers={"Retry-After": str(wait)})
    _send_new_code(user, db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/verify", response_model=Token)
def verify_email(data: VerifyCode, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Check the 6-digit code. Five wrong tries and the code stops working."""
    if user.email_verified:
        return _token_for(user)
    expires = _aware(user.verify_code_expires)
    if user.verify_code_hash is None or expires is None or expires < _now():
        raise HTTPException(400, "This code has expired. Ask for a new one.")
    if user.verify_attempts >= MAX_CODE_ATTEMPTS:
        raise HTTPException(429, "Too many wrong codes. Ask for a new one.")
    # compare_digest takes the same time whether the first or last digit is wrong.
    if not hmac.compare_digest(_hash_code(user, data.code), user.verify_code_hash):
        user.verify_attempts += 1
        db.commit()
        raise HTTPException(400, "That code is not right. Check the email and try again.")

    user.email_verified = True
    user.verify_code_hash = None
    user.verify_code_expires = None
    user.role = role_for(user)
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
