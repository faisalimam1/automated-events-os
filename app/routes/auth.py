"""
auth.py (routes)
----------------
Authentication endpoints:

  POST /auth/google              Google OAuth
  POST /auth/register            Email/password signup
  POST /auth/login               Email/password login
  GET  /auth/me                  Current user (from JWT)
  POST /auth/password/forgot     Request password reset email
  POST /auth/password/reset      Consume reset token, set new password
  POST /auth/email/verify/send   Send / resend verification email
  POST /auth/email/verify        Consume verify token, mark email verified
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlmodel import Session, select

from app.core.config import settings
from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.core.security import (
    consume_token,
    email_verify_ttl,
    hash_password,
    issue_token,
    password_reset_ttl,
)
from app.models.user import User, UserResponse
from app.services import audit_service
from app.services.auth_service import (
    get_current_user,
    login_or_create_user,
    login_with_password,
    register_with_password,
)
from app.services.email_service import (
    send_password_reset_email,
    send_verify_email,
)
from app.utils.database import get_session

router = APIRouter(prefix="/auth", tags=["Authentication"])
log = get_logger(__name__)


# ─── Schemas ────────────────────────────────────────────────────────────────

class GoogleLoginRequest(BaseModel):
    id_token: str


class RegisterRequest(BaseModel):
    email: EmailStr
    name: str
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    token: str
    user: UserResponse


class EmailOnly(BaseModel):
    email: EmailStr


class PasswordResetRequest(BaseModel):
    token: str
    new_password: str


class TokenOnly(BaseModel):
    token: str


def _resp(user: User, token: str) -> LoginResponse:
    return LoginResponse(
        token=token,
        user=UserResponse(
            id=user.id, email=user.email, name=user.name,
            avatar_url=user.avatar_url, role=user.role,
            email_verified=user.email_verified,
        ),
    )


# ─── Google OAuth ───────────────────────────────────────────────────────────

@router.post("/google", response_model=LoginResponse)
@limiter.limit(settings.RATE_LIMIT_LOGIN)
async def google_login(request: Request, payload: GoogleLoginRequest, session: Session = Depends(get_session)):
    user, token = await login_or_create_user(payload.id_token, session)
    audit_service.record(
        action="auth.login.google",
        actor_user_id=user.id, actor_email=user.email,
        request_id=getattr(request.state, "request_id", None),
    )
    return _resp(user, token)


# ─── Email/password ─────────────────────────────────────────────────────────

@router.post("/register", response_model=LoginResponse)
@limiter.limit(settings.RATE_LIMIT_LOGIN)
def register(request: Request, payload: RegisterRequest, session: Session = Depends(get_session)):
    try:
        user, token = register_with_password(
            email=payload.email, name=payload.name, password=payload.password, session=session,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Issue verify email
    raw = issue_token(session, user_id=user.id, purpose="email_verify", ttl=email_verify_ttl())
    send_verify_email(user.email, raw)

    audit_service.record(
        action="auth.register",
        actor_user_id=user.id, actor_email=user.email,
        request_id=getattr(request.state, "request_id", None),
    )
    return _resp(user, token)


@router.post("/login", response_model=LoginResponse)
@limiter.limit(settings.RATE_LIMIT_LOGIN)
def login(request: Request, payload: LoginRequest, session: Session = Depends(get_session)):
    user, token = login_with_password(email=payload.email, password=payload.password, session=session)
    audit_service.record(
        action="auth.login.password",
        actor_user_id=user.id, actor_email=user.email,
        request_id=getattr(request.state, "request_id", None),
    )
    return _resp(user, token)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=current_user.id, email=current_user.email, name=current_user.name,
        avatar_url=current_user.avatar_url, role=current_user.role,
        email_verified=current_user.email_verified,
    )


# ─── Password reset ─────────────────────────────────────────────────────────

@router.post("/password/forgot")
@limiter.limit("3/minute")
def forgot_password(request: Request, payload: EmailOnly, session: Session = Depends(get_session)):
    """
    Always return 200, even if the email isn't on file — avoids leaking
    which addresses are registered.
    """
    user = session.exec(select(User).where(User.email == payload.email.lower())).first()
    if user:
        raw = issue_token(session, user_id=user.id, purpose="password_reset", ttl=password_reset_ttl())
        send_password_reset_email(user.email, raw)
        audit_service.record(
            action="auth.password.forgot",
            actor_user_id=user.id, actor_email=user.email,
            request_id=getattr(request.state, "request_id", None),
        )
    return {"status": "ok", "message": "If an account exists, we emailed a reset link."}


@router.post("/password/reset")
@limiter.limit("5/minute")
def reset_password(request: Request, payload: PasswordResetRequest, session: Session = Depends(get_session)):
    user_id = consume_token(session, raw_token=payload.token, purpose="password_reset")
    if not user_id:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired.")
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired.")
    try:
        user.password_hash = hash_password(payload.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    session.add(user)
    session.commit()
    audit_service.record(
        action="auth.password.reset",
        actor_user_id=user.id, actor_email=user.email,
        request_id=getattr(request.state, "request_id", None),
    )
    return {"status": "ok"}


# ─── Email verification ─────────────────────────────────────────────────────

@router.post("/email/verify/send")
@limiter.limit("3/minute")
def send_verification(request: Request, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    if current_user.email_verified:
        return {"status": "already_verified"}
    raw = issue_token(session, user_id=current_user.id, purpose="email_verify", ttl=email_verify_ttl())
    send_verify_email(current_user.email, raw)
    return {"status": "sent"}


@router.post("/email/verify")
def confirm_email(payload: TokenOnly, session: Session = Depends(get_session)):
    user_id = consume_token(session, raw_token=payload.token, purpose="email_verify")
    if not user_id:
        raise HTTPException(status_code=400, detail="Verification link is invalid or expired.")
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=400, detail="Verification link is invalid or expired.")
    user.email_verified = True
    session.add(user)
    session.commit()
    return {"status": "ok"}
