"""Tests for the password hashing + token helpers."""
import pytest

from app.core.security import (
    consume_token, hash_password, issue_token, password_reset_ttl, verify_password,
)


def test_password_round_trip():
    hashed = hash_password("correct horse battery staple")
    assert verify_password("correct horse battery staple", hashed)
    assert not verify_password("wrong", hashed)


def test_password_too_short():
    with pytest.raises(ValueError):
        hash_password("short")


def test_token_single_use(session):
    raw = issue_token(session, user_id=42, purpose="password_reset", ttl=password_reset_ttl())
    assert consume_token(session, raw_token=raw, purpose="password_reset") == 42
    # Replay must fail
    assert consume_token(session, raw_token=raw, purpose="password_reset") is None


def test_token_wrong_purpose(session):
    raw = issue_token(session, user_id=1, purpose="password_reset", ttl=password_reset_ttl())
    assert consume_token(session, raw_token=raw, purpose="email_verify") is None
