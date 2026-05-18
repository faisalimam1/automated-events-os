"""
integrations.py (route)
-----------------------
External integration endpoints:

  POST /api/v1/integrations/google-form         Google Forms webhook intake
  POST /api/v1/integrations/sheets/export/{event}  Export evaluations to Google Sheets
  POST /api/v1/integrations/chat/broadcast      admin: post to Slack + Discord

The Google Forms webhook expects a shared-secret header (HMAC is overkill
for a free-tier MVP; rotate the secret periodically).
"""

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.submission import Submission
from app.services.auth_service import require_admin
from app.services.chat_notifier import broadcast as chat_broadcast
from app.utils.database import get_session

router = APIRouter(prefix="/api/v1/integrations", tags=["Integrations"])
log = get_logger(__name__)


# ─── Google Forms intake webhook ────────────────────────────────────────────

class GoogleFormSubmission(BaseModel):
    team_name: str
    team_email: str
    event_name: str
    project_title: str | None = None
    project_description: str | None = None
    extra: dict[str, Any] | None = None


@router.post("/google-form")
def google_form_intake(
    payload: GoogleFormSubmission,
    x_form_secret: str | None = Header(default=None, alias="X-Form-Secret"),
    session: Session = Depends(get_session),
):
    expected = settings.GOOGLE_FORM_WEBHOOK_SECRET
    if not expected:
        raise HTTPException(status_code=503, detail="Google Form intake not configured.")
    if x_form_secret != expected:
        raise HTTPException(status_code=401, detail="Bad secret.")

    sub = Submission(
        team_name=payload.team_name,
        team_email=payload.team_email,
        event_name=payload.event_name,
        status="received_from_form",
    )
    session.add(sub)
    session.commit()
    session.refresh(sub)
    log.info("integrations.google_form.created", submission_id=sub.id, team=sub.team_name)
    return {"submission_id": sub.id, "status": sub.status}


# ─── Google Sheets export ───────────────────────────────────────────────────

@router.post("/sheets/export/{event_name}")
def sheets_export(event_name: str, _admin = Depends(require_admin)):
    try:
        from app.services.sheets_service import export_event_evaluations
    except ImportError as exc:
        raise HTTPException(status_code=503, detail=f"sheets_service unavailable: {exc}")
    return export_event_evaluations(event_name)


# ─── Chat broadcast ─────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    message: str


@router.post("/chat/broadcast")
def chat_broadcast_route(payload: ChatMessage, _admin = Depends(require_admin)):
    return chat_broadcast(payload.message)
