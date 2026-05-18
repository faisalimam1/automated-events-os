"""
security.py
-----------
Password hashing + single-use token helpers.

We avoid passlib's heavier dependencies by using stdlib hashlib (PBKDF2-HMAC-SHA256).
That gives us constant-time verify and salted hashes without pulling in bcrypt.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

from sqlmodel import Session, select

from app.core.config import settings
from app.models.user import AuthToken

_PBKDF2_ITERATIONS = 240_000
_SALT_BYTES = 16
_HASH_BYTES = 32


# ─── Passwords ───────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    salt = os.urandom(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS, _HASH_BYTES)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: Optional[str]) -> bool:
    if not stored:
        return False
    try:
        algo, iters_s, salt_hex, digest_hex = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        iters = int(iters_s)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, AttributeError):
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters, len(expected))
    return hmac.compare_digest(candidate, expected)


# ─── Single-use tokens (password reset, email verify) ────────────────────────

def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def issue_token(session: Session, *, user_id: int, purpose: str, ttl: timedelta) -> str:
    """Create an AuthToken row and return the plaintext token to email out."""
    raw = secrets.token_urlsafe(32)
    token = AuthToken(
        user_id=user_id,
        token_hash=_hash_token(raw),
        purpose=purpose,
        expires_at=datetime.utcnow() + ttl,
    )
    session.add(token)
    session.commit()
    return raw


def consume_token(session: Session, *, raw_token: str, purpose: str) -> Optional[int]:
    """
    Look up a token. Returns the user_id if valid; None otherwise.
    Marks the token as used so it can't be replayed.
    """
    stmt = select(AuthToken).where(
        AuthToken.token_hash == _hash_token(raw_token),
        AuthToken.purpose == purpose,
    )
    record = session.exec(stmt).first()
    if not record:
        return None
    if record.used_at is not None:
        return None
    if record.expires_at < datetime.utcnow():
        return None
    record.used_at = datetime.utcnow()
    session.add(record)
    session.commit()
    return record.user_id


def password_reset_ttl() -> timedelta:
    return timedelta(minutes=settings.PASSWORD_RESET_TTL_MINUTES)


def email_verify_ttl() -> timedelta:
    return timedelta(hours=settings.EMAIL_VERIFY_TTL_HOURS)
