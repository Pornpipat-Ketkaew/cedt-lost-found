"""The shape of the JSON that goes in and out of the API.

models.py describes the database. This file describes the API.
They are separate on purpose: the database stores things (password hashes,
secret details) that the API must never send to the wrong person.
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

PostType = Literal["LOST", "FOUND"]
PostStatus = Literal["open", "returned"]
ClaimStatus = Literal["pending", "approved", "rejected"]
Category = Literal[
    "electronics", "wallet", "id-card", "keys", "bag",
    "bottle", "clothing", "stationery", "other",
]


class Input(BaseModel):
    """Base for everything the user sends: trims spaces, rejects unknown fields."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Output(BaseModel):
    """Base for everything we send back: can be built from database objects."""

    model_config = ConfigDict(from_attributes=True)


# ---------- Users ----------

class UserCreate(Input):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    # bcrypt only reads the first 72 bytes, so longer passwords are refused.
    password: str = Field(min_length=8, max_length=72)
    student_id: str | None = Field(default=None, pattern=r"^\d{10}$", description="10 digits")
    discord: str | None = Field(default=None, max_length=40)

    @field_validator("student_id", "discord", mode="before")
    @classmethod
    def blank_to_none(cls, value):
        return value or None


class UserUpdate(Input):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    discord: str | None = Field(default=None, max_length=40)


class UserPublic(Output):
    """What everyone can see about a user."""

    id: int
    name: str
    role: str


class UserMe(UserPublic):
    """What you can see about yourself."""

    email: str
    student_id: str | None
    discord: str | None
    created_at: datetime
    email_verified: bool
    needs_verification: bool


class VerifyCode(Input):
    code: str = Field(pattern=r"^\d{6}$", description="The 6-digit code from the email")


class Contact(Output):
    """Shared only between the two people of an approved claim."""

    name: str
    email: str
    discord: str | None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserMe


# ---------- Posts ----------

class PostCreate(Input):
    type: PostType
    title: str = Field(min_length=3, max_length=100)
    detail: str = Field(min_length=1, max_length=2000)
    category: Category
    place: str = Field(min_length=2, max_length=100)
    pickup_point: str | None = Field(default=None, max_length=100)
    secret_detail: str | None = Field(default=None, max_length=500)

    @field_validator("pickup_point", "secret_detail", mode="before")
    @classmethod
    def blank_to_none(cls, value):
        return value or None

    @model_validator(mode="after")
    def secret_only_for_found(self):
        if self.type == "LOST" and self.secret_detail:
            raise ValueError("Only FOUND posts can have a secret detail")
        return self


class PostUpdate(Input):
    title: str | None = Field(default=None, min_length=3, max_length=100)
    detail: str | None = Field(default=None, min_length=1, max_length=2000)
    category: Category | None = None
    place: str | None = Field(default=None, min_length=2, max_length=100)
    pickup_point: str | None = Field(default=None, max_length=100)
    secret_detail: str | None = Field(default=None, max_length=500)


class PostOut(Output):
    """A post as anyone can see it. Note: no secret_detail here."""

    id: int
    type: PostType
    title: str
    detail: str
    category: str
    place: str
    pickup_point: str | None
    photo_url: str | None
    status: PostStatus
    created_at: datetime
    returned_at: datetime | None
    author: UserPublic


class PostDetail(PostOut):
    """A single post. secret_detail is filled in ONLY for the person who posted it."""

    is_owner: bool = False
    secret_detail: str | None = None
    claim_count: int = 0


class PostPage(BaseModel):
    items: list[PostOut]
    total: int
    limit: int
    offset: int


# ---------- Claims ----------

class ClaimCreate(Input):
    message: str = Field(min_length=10, max_length=1000)


class ClaimOut(Output):
    id: int
    post_id: int
    message: str
    status: ClaimStatus
    has_proof_photo: bool
    created_at: datetime
    decided_at: datetime | None
    claimer: UserPublic


class ClaimForPoster(ClaimOut):
    """What the person who posted sees: includes how to contact the claimer."""

    claimer_contact: Contact


class MyClaim(ClaimOut):
    """What the claimer sees: the post, and the poster's contact once approved."""

    post: PostOut
    poster_contact: Contact | None = None
