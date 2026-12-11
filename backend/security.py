"""Passwords, login tokens, and "who is calling?" checks."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

import config
from database import get_db
from models import User

ALGORITHM = "HS256"

# Tells FastAPI (and the /docs page) that tokens come from POST /auth/login.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)


# ---------- Passwords ----------

def hash_password(password: str) -> str:
    """Scramble a password so the database never stores the real one."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


# Used when the email doesn't exist, so a wrong email takes as long as a
# wrong password. Otherwise an attacker could time requests to find real emails.
_DUMMY_HASH = hash_password("not-a-real-password")


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None
    return user if verify_password(password, user.password_hash) else None


# ---------- Tokens ----------

def create_access_token(user_id: int) -> str:
    """A signed 'ID card' that says which user this is and when it expires."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=config.TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, config.SECRET_KEY, algorithm=ALGORITHM)


def _user_from_token(token: str | None, db: Session) -> User | None:
    if not token:
        return None
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    user = db.get(User, user_id)
    if user is not None and user.role != role_for(user):
        # STAFF_EMAILS changed since this token was made: apply it right away.
        user.role = role_for(user)
        db.commit()
    return user


# ---------- Dependencies used by the routes ----------

def get_current_user(
    token: str | None = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    """For routes that need a logged-in user. Answers 401 otherwise."""
    user = _user_from_token(token, db)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please log in",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_optional_user(
    token: str | None = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User | None:
    """For public routes that show a little more to a logged-in user."""
    return _user_from_token(token, db)


def get_verified_user(user: User = Depends(get_current_user)) -> User:
    """For actions that need a proven email: posting and claiming."""
    if user.needs_verification:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Please verify your email first")
    return user


# ---------- Roles ----------

def role_for(user: User) -> str:
    """Staff rights need BOTH a staff email in the settings AND a verified email.
    Without the second check, whoever registered a TA's address first would get staff."""
    return "staff" if user.email in config.STAFF_EMAILS and user.email_verified else "student"
