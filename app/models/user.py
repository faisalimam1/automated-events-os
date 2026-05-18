"""
user.py
-------
User model.

Roles (read-only enum, enforced in code):
  applicant — default; can submit, see their own team
  judge     — can view all submissions, override scores
  mentor    — visible to mentor matchmaking
  admin     — full access

Auth sources:
  google_id   — for Google OAuth users
  password_hash — for email/password users
A user may have one or both (link account later).

ID skill: token tables live alongside this for password reset and
email verification.
"""
from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field


ROLE_APPLICANT = "applicant"
ROLE_JUDGE = "judge"
ROLE_MENTOR = "mentor"
ROLE_ADMIN = "admin"
ALL_ROLES = {ROLE_APPLICANT, ROLE_JUDGE, ROLE_MENTOR, ROLE_ADMIN}


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    google_id: Optional[str] = Field(default=None, unique=True, index=True)
    email: str = Field(unique=True, index=True)
    name: str
    avatar_url: Optional[str] = Field(default=None)
    role: str = Field(default=ROLE_APPLICANT)
    password_hash: Optional[str] = Field(default=None)
    email_verified: bool = Field(default=False)
    # Profile data used by mentor matchmaking — comma- or json-encoded.
    skills_json: Optional[str] = Field(default=None)
    bio: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: datetime = Field(default_factory=datetime.utcnow)


class UserResponse(SQLModel):
    id: int
    email: str
    name: str
    avatar_url: Optional[str]
    role: str
    email_verified: bool = False


class AuthToken(SQLModel, table=True):
    """Single-use tokens for password reset and email verification."""

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    token_hash: str = Field(unique=True, index=True)
    purpose: str = Field(index=True)   # "password_reset" | "email_verify"
    expires_at: datetime
    used_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
