"""Database tables. Each class is one table, each attribute is one column."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, ForeignKey, Index, LargeBinary, String, Text, UniqueConstraint, func
from sqlalchemy.sql import false as sql_false
from sqlalchemy.orm import Mapped, mapped_column, relationship

import config
from database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    student_id: Mapped[str | None] = mapped_column(String(20), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))  # never the real password
    discord: Mapped[str | None] = mapped_column(String(40))
    role: Mapped[str] = mapped_column(String(10), default="student")  # student | staff
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Email verification: a 6-digit code is emailed, and only its hash is stored.
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default=sql_false())
    verify_code_hash: Mapped[str | None] = mapped_column(String(64))
    verify_code_expires: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verify_code_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verify_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    posts: Mapped[list["Post"]] = relationship(back_populates="author", passive_deletes=True)

    @property
    def is_staff(self) -> bool:
        return self.role == "staff"

    @property
    def needs_verification(self) -> bool:
        """True if the server requires a verified email and this one isn't yet."""
        return config.EMAIL_VERIFICATION and not self.email_verified


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(5))  # LOST | FOUND
    title: Mapped[str] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(20))
    place: Mapped[str] = mapped_column(String(100))
    pickup_point: Mapped[str | None] = mapped_column(String(100))
    secret_detail: Mapped[str | None] = mapped_column(Text)  # FOUND posts only, never public
    photo: Mapped[str | None] = mapped_column(String(80))  # key of a row in "photos"
    status: Mapped[str] = mapped_column(String(10), default="open")  # open | returned
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    author: Mapped[User] = relationship(back_populates="posts", lazy="joined")
    claims: Mapped[list["Claim"]] = relationship(
        back_populates="post", cascade="all, delete-orphan", passive_deletes=True
    )

    # The home page always asks for "open posts, newest first", so index exactly that.
    __table_args__ = (Index("ix_posts_status_created", "status", "created_at"),)

    @property
    def photo_url(self) -> str | None:
        return f"/photos/{self.photo}" if self.photo else None


class Claim(Base):
    """'This is mine' on a FOUND post, or 'I found it' on a LOST post."""

    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    claimer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    message: Mapped[str] = mapped_column(Text)
    proof_photo: Mapped[str | None] = mapped_column(String(80))  # private, served with a login check
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending | approved | rejected
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    post: Mapped[Post] = relationship(back_populates="claims")
    claimer: Mapped[User] = relationship(lazy="joined")

    # One person can claim the same post only once.
    __table_args__ = (UniqueConstraint("post_id", "claimer_id", name="uq_claim_once_per_user"),)

    @property
    def has_proof_photo(self) -> bool:
        return self.proof_photo is not None


class Photo(Base):
    """Image bytes, stored in the database.

    Free hosting (like Render) wipes its disk on every restart, so photos saved
    as files would disappear. Keeping them in PostgreSQL means one place to back up.
    """

    __tablename__ = "photos"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)  # e.g. "posts/3f2a...jpg"
    data: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
