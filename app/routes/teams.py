"""
teams.py (routes)
-----------------
Team registration and management for authenticated applicants.

POST /api/v1/teams              → create/update draft team
POST /api/v1/teams/{id}/submit  → lock + submit for review
GET  /api/v1/teams/my           → get my team for active event
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.utils.database import get_session
from app.services.auth_service import get_current_user
from app.services.team_service import (
    create_or_update_team, lock_and_submit_team, get_team_for_user
)
from app.models.team import TeamRegisterRequest, TeamResponse
from app.models.event import Event
from app.models.user import User

router = APIRouter(prefix="/api/v1/teams", tags=["Teams"])


def _get_active_event_id(session: Session) -> int:
    event = session.exec(select(Event).where(Event.is_active == True)).first()
    if not event:
        raise HTTPException(status_code=404, detail="No active event. Registration is not open.")
    return event.id


@router.get("/my", response_model=TeamResponse | None)
def get_my_team(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    event_id = _get_active_event_id(session)
    return get_team_for_user(user.id, event_id, session)


@router.post("", response_model=TeamResponse)
def register_team(
    payload: TeamRegisterRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    event_id = _get_active_event_id(session)
    return create_or_update_team(payload, user, event_id, session)


@router.post("/{team_id}/submit", response_model=TeamResponse)
def submit_team_for_review(
    team_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    return lock_and_submit_team(team_id, user, session)
