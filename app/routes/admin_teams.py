"""
admin_teams.py (routes)
-----------------------
Admin-only team management endpoints.

GET   /api/v1/admin/teams              → list all teams (all events)
GET   /api/v1/admin/teams/{event_id}   → list teams for specific event
PATCH /api/v1/admin/teams/{id}/status  → approve or reject
POST  /api/v1/admin/teams/{id}/feedback → send feedback comment
"""
from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.utils.database import get_session
from app.services.auth_service import require_admin
from app.services.team_service import update_team_status, send_feedback
from app.models.team import Team, TeamMember, TeamResponse, TeamStatusUpdate, AdminFeedbackRequest
from app.models.user import User

router = APIRouter(prefix="/api/v1/admin", tags=["Admin — Teams"])


def _build_response(team: Team, session: Session) -> TeamResponse:
    members = session.exec(select(TeamMember).where(TeamMember.team_id == team.id)).all()
    return TeamResponse.from_db(team, list(members))


@router.get("/teams", response_model=list[TeamResponse])
def list_all_teams(
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    teams = session.exec(select(Team)).all()
    return [_build_response(t, session) for t in teams]


@router.get("/teams/event/{event_id}", response_model=list[TeamResponse])
def list_teams_by_event(
    event_id: int,
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    teams = session.exec(select(Team).where(Team.event_id == event_id)).all()
    return [_build_response(t, session) for t in teams]


@router.patch("/teams/{team_id}/status", response_model=TeamResponse)
def update_status(
    team_id: int,
    payload: TeamStatusUpdate,
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    return update_team_status(team_id, payload, session)


@router.post("/teams/{team_id}/feedback", response_model=TeamResponse)
def post_feedback(
    team_id: int,
    payload: AdminFeedbackRequest,
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    return send_feedback(team_id, payload.feedback, session)
