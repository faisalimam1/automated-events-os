"""
audit.py (route)
----------------
Admin-only view of the immutable audit log.
"""

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.models.audit import AuditEvent
from app.services import audit_service
from app.services.auth_service import require_admin
from app.utils.database import get_session

router = APIRouter(prefix="/api/v1/audit", tags=["Audit"])


@router.get("/", response_model=list[AuditEvent])
def list_audit(
    limit: int = Query(default=200, ge=1, le=1000),
    session: Session = Depends(get_session),
    _admin = Depends(require_admin),
):
    return audit_service.list_recent(session, limit=limit)
