"""
auth_service.py
---------------
Authentication core:
  - Google OAuth login (verify ID/access token, JWT issue)
  - Email/password register, login, password reset, email verify
  - JWT decode + role-based dependency factories
  - First admin/judge/mentor seeded from ADMIN_EMAILS / JUDGE_EMAILS / MENTOR_EMAILS

Roles checked via require_admin / require_judge_or_admin / require_role(...).
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import Iterable, Optional

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlmodel import Session, select

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import hash_password, verify_password
from app.models.user import (
    ALL_ROLES,
    ROLE_ADMIN,
    ROLE_APPLICANT,
    ROLE_JUDGE,
    ROLE_MENTOR,
    User,
)
from app.utils.database import get_session

log = get_logger(__name__)
security = HTTPBearer(auto_error=True)


# ─── Role assignment ─────────────────────────────────────────────────────────

def _initial_role_for(email: str) -> str:
    e = email.strip().lower()
    if e in {x.lower() for x in settings.ADMIN_EMAILS}:
        return ROLE_ADMIN
    if e in {x.lower() for x in settings.JUDGE_EMAILS}:
        return ROLE_JUDGE
    if e in {x.lower() for x in settings.MENTOR_EMAILS}:
        return ROLE_MENTOR
    return ROLE_APPLICANT


# ─── JWT issuance ────────────────────────────────────────────────────────────

def _create_jwt(user: User) -> str:
    expire = datetime.utcnow() + timedelta(days=settings.JWT_EXPIRE_DAYS)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


# ─── Google OAuth ────────────────────────────────────────────────────────────

async def verify_google_token(token: str) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.get("https://oauth2.googleapis.com/tokeninfo", params={"id_token": token})
        if r.status_code == 200:
            return r.json()
        r2 = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {token}"},
        )
        if r2.status_code == 200:
            return r2.json()
    raise HTTPException(status_code=401, detail="Invalid Google token.")


async def login_or_create_user(id_token: str, session: Session) -> tuple[User, str]:
    info = await verify_google_token(id_token)
    google_id = info.get("sub")
    email = info.get("email")
    name = info.get("name", email)
    avatar_url = info.get("picture")
    if not google_id or not email:
        raise HTTPException(status_code=401, detail="Google token missing required fields.")

    user = session.exec(select(User).where(User.google_id == google_id)).first()
    if not user:
        # Some users may have signed up with a password first; link them.
        user = session.exec(select(User).where(User.email == email)).first()

    if user:
        user.google_id = google_id
        user.last_login = datetime.utcnow()
        user.name = name
        user.avatar_url = avatar_url
        user.email_verified = True
    else:
        user = User(
            google_id=google_id,
            email=email,
            name=name,
            avatar_url=avatar_url,
            role=_initial_role_for(email),
            email_verified=True,
        )
        session.add(user)

    session.add(user)
    session.commit()
    session.refresh(user)
    return user, _create_jwt(user)


# ─── Email / password ────────────────────────────────────────────────────────

def register_with_password(*, email: str, name: str, password: str, session: Session) -> tuple[User, str]:
    email_n = email.strip().lower()
    existing = session.exec(select(User).where(User.email == email_n)).first()
    if existing and existing.password_hash:
        raise HTTPException(status_code=409, detail="An account with that email already exists.")
    user = existing or User(email=email_n, name=name.strip() or email_n)
    user.name = name.strip() or user.name
    user.password_hash = hash_password(password)
    if not user.role:
        user.role = _initial_role_for(email_n)
    if not user.id:
        user.role = user.role or _initial_role_for(email_n)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user, _create_jwt(user)


def login_with_password(*, email: str, password: str, session: Session) -> tuple[User, str]:
    email_n = email.strip().lower()
    user = session.exec(select(User).where(User.email == email_n)).first()
    if not user or not verify_password(password, user.password_hash):
        # Generic message — don't leak account existence.
        raise HTTPException(status_code=401, detail="Invalid credentials.")
    user.last_login = datetime.utcnow()
    session.add(user)
    session.commit()
    session.refresh(user)
    return user, _create_jwt(user)


# ─── JWT verification + role guards ──────────────────────────────────────────

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: Session = Depends(get_session),
) -> User:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token.")
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")
    return user


def require_role(*allowed: str):
    """Factory: returns a dependency that lets only users with one of these roles through."""
    allowed_set = set(allowed)
    invalid = allowed_set - ALL_ROLES
    if invalid:
        raise ValueError(f"Unknown role(s): {invalid}")

    def _dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_set:
            raise HTTPException(status_code=403, detail=f"Requires role: {sorted(allowed_set)}.")
        return user

    return _dep


# Convenience pre-built guards.
require_admin = require_role(ROLE_ADMIN)
require_judge_or_admin = require_role(ROLE_JUDGE, ROLE_ADMIN)
require_mentor_or_admin = require_role(ROLE_MENTOR, ROLE_ADMIN)


# ─── Optional helpers ────────────────────────────────────────────────────────

def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    session: Session = Depends(get_session),
) -> Optional[User]:
    """Like get_current_user but returns None instead of 401 — used by public-ish endpoints."""
    if credentials is None:
        return None
    try:
        return get_current_user(credentials, session)
    except HTTPException:
        return None
