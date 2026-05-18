"""
mentors.py (route)
------------------
Mentor profile + matchmaking endpoints.

  PUT  /api/v1/mentors/me/profile          mentor: update bio + skills
  GET  /api/v1/mentors/match/{team_id}     admin/mentor: ranked mentor matches
  POST /api/v1/mentors/notify/{team_id}    admin: email top mentors about a team
"""

import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from app.models.team import Team
from app.models.user import ROLE_MENTOR, User
from app.services.auth_service import (
    get_current_user, require_admin, require_mentor_or_admin,
)
from app.services.email_service import send_mentor_invite_email
from app.services.mentor_matching import match_mentors
from app.utils.database import get_session

router = APIRouter(prefix="/api/v1/mentors", tags=["Mentors"])


class MentorProfileUpdate(BaseModel):
    bio: str
    skills: list[str]


@router.put("/me/profile")
def update_my_mentor_profile(
    payload: MentorProfileUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if user.role != ROLE_MENTOR and user.role != "admin":
        raise HTTPException(status_code=403, detail="Mentor role required.")
    user.bio = payload.bio.strip() or None
    user.skills_json = json.dumps(payload.skills) if payload.skills else None
    session.add(user)
    session.commit()
    return {"status": "ok"}


@router.get("/match/{team_id}")
def match_for_team(
    team_id: int,
    top_k: int = 3,
    _user = Depends(require_mentor_or_admin),
    session: Session = Depends(get_session),
):
    if not session.get(Team, team_id):
        raise HTTPException(status_code=404, detail="Team not found.")
    matches = match_mentors(team_id, top_k=top_k, session=session)
    return [m.__dict__ for m in matches]


@router.post("/notify/{team_id}")
def notify_matches(
    team_id: int,
    top_k: int = 3,
    _admin = Depends(require_admin),
    session: Session = Depends(get_session),
):
    team = session.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found.")
    matches = match_mentors(team_id, top_k=top_k, session=session)
    for m in matches:
        send_mentor_invite_email(m.email, team.team_name, team.project_title)
    return {"notified": [m.email for m in matches]}
