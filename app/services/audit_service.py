"""
audit_service.py
----------------
Write to the immutable audit log.

Call from any route that mutates privileged state. Failures are logged
but never raised — audit must not break the user's action.
"""
from __future__ import annotations

from typing import Any, Optional

from sqlmodel import Session

from app.core.logging import get_logger
from app.models.audit import AuditEvent, serialize_payload
from app.utils.database import engine

log = get_logger(__name__)


def record(
    *,
    action: str,
    actor_user_id: Optional[int] = None,
    actor_email: Optional[str] = None,
    target_type: Optional[str] = None,
    target_id: Optional[str | int] = None,
    request_id: Optional[str] = None,
    payload: Optional[dict[str, Any]] = None,
) -> None:
    """Append one audit event. Swallows errors — never bubbles up."""
    try:
        with Session(engine) as session:
            event = AuditEvent(
                action=action,
                actor_user_id=actor_user_id,
                actor_email=actor_email,
                target_type=target_type,
                target_id=str(target_id) if target_id is not None else None,
                request_id=request_id,
                payload_json=serialize_payload(payload),
            )
            session.add(event)
            session.commit()
        log.info("audit.recorded", action=action, target_type=target_type, target_id=target_id)
    except Exception as exc:  # pragma: no cover
        log.error("audit.write_failed", action=action, error=str(exc))


def list_recent(session: Session, limit: int = 200) -> list[AuditEvent]:
    """Return the most recent audit events, newest first."""
    from sqlmodel import select

    stmt = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)
    return list(session.exec(stmt))
