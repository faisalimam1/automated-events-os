"""
team_service.py
---------------
Team registration, validation, and management.

Validation rules (hard block):
  - Max 5 members
  - At least 1 male member
  - At least ceil(size/2) female members
  - No duplicate emails within team
  - Team name unique per event
  - Cannot edit after locked
"""
import math
from datetime import datetime
from fastapi import HTTPException
from sqlmodel import Session, select

from app.models.team import Team, TeamMember, TeamRegisterRequest, TeamResponse, TeamStatusUpdate
from app.models.user import User
from app.services.sheets_service import write_team_to_sheets
from app.services.email_service import (
    send_team_registered_email,
    send_team_status_email,
    send_admin_feedback_email,
)


def _validate_members(members: list) -> None:
    if len(members) < 1:
        raise HTTPException(status_code=400, detail="Team must have at least 1 member.")
    if len(members) > 5:
        raise HTTPException(status_code=400, detail="Team cannot have more than 5 members.")

    emails = [m.email.lower() for m in members]
    if len(emails) != len(set(emails)):
        raise HTTPException(status_code=400, detail="Duplicate emails found in team members.")

    genders = [m.gender.strip().lower() for m in members]
    male_count = sum(1 for g in genders if g == "male")
    female_count = sum(1 for g in genders if g == "female")
    required_female = math.ceil(len(members) / 2)

    if male_count < 1:
        raise HTTPException(status_code=400, detail="Team must have at least 1 male member.")
    if female_count < required_female:
        raise HTTPException(
            status_code=400,
            detail=f"Team must be at least 50% female. Need {required_female} female member(s), got {female_count}.",
        )


def create_or_update_team(
    request: TeamRegisterRequest,
    user: User,
    event_id: int,
    session: Session,
) -> TeamResponse:
    """Create a new team or update existing draft team for this user + event."""
    _validate_members(request.members)

    # Check if user already has a team for this event
    existing = session.exec(
        select(Team).where(Team.lead_user_id == user.id, Team.event_id == event_id)
    ).first()

    if existing and existing.locked_at:
        raise HTTPException(status_code=400, detail="Team is locked and cannot be edited.")

    # Check team name uniqueness per event (ignore own team)
    name_conflict = session.exec(
        select(Team).where(
            Team.event_id == event_id,
            Team.team_name == request.team_name,
        )
    ).first()
    if name_conflict and (not existing or name_conflict.id != existing.id):
        raise HTTPException(status_code=400, detail=f"Team name '{request.team_name}' is already taken.")

    if existing:
        # Update existing draft
        existing.team_name = request.team_name
        existing.project_title = request.project_title
        existing.project_description = request.project_description
        existing.updated_at = datetime.utcnow()
        session.add(existing)

        # Delete old members and re-add
        old_members = session.exec(select(TeamMember).where(TeamMember.team_id == existing.id)).all()
        for m in old_members:
            session.delete(m)
        session.flush()
        team = existing
    else:
        team = Team(
            event_id=event_id,
            lead_user_id=user.id,
            team_name=request.team_name,
            project_title=request.project_title,
            project_description=request.project_description,
            status="draft",
        )
        session.add(team)
        session.flush()

    # Add members
    for i, m in enumerate(request.members):
        member = TeamMember(
            team_id=team.id,
            name=m.name,
            email=m.email,
            phone=m.phone,
            usn=m.usn,
            branch=m.branch,
            semester=m.semester,
            gender=m.gender,
            is_lead=(i == 0),
        )
        session.add(member)

    session.commit()
    session.refresh(team)
    members = session.exec(select(TeamMember).where(TeamMember.team_id == team.id)).all()
    return TeamResponse.from_db(team, members)


def lock_and_submit_team(team_id: int, user: User, session: Session) -> TeamResponse:
    """Lock team details and submit for admin review."""
    team = session.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found.")
    if team.lead_user_id != user.id:
        raise HTTPException(status_code=403, detail="Not your team.")
    if team.locked_at:
        raise HTTPException(status_code=400, detail="Already submitted for review.")

    members = session.exec(select(TeamMember).where(TeamMember.team_id == team.id)).all()
    if not members:
        raise HTTPException(status_code=400, detail="Add team members before submitting.")

    team.locked_at = datetime.utcnow()
    team.status = "pending_review"
    team.updated_at = datetime.utcnow()
    session.add(team)
    session.commit()
    session.refresh(team)

    # Write to Google Sheets immediately
    try:
        write_team_to_sheets(team, list(members))
    except Exception as e:
        print(f"[Sheets] Failed to write team {team.id}: {e}")

    # Send confirmation emails to all members
    try:
        send_team_registered_email(team, list(members))
    except Exception as e:
        print(f"[Email] Failed to send registration email: {e}")

    return TeamResponse.from_db(team, list(members))


def update_team_status(
    team_id: int,
    update: TeamStatusUpdate,
    session: Session,
) -> TeamResponse:
    """Admin: approve or reject a team."""
    if update.status not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Status must be 'approved' or 'rejected'.")

    team = session.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found.")

    team.status = update.status
    team.admin_feedback = update.feedback
    team.updated_at = datetime.utcnow()
    session.add(team)
    session.commit()
    session.refresh(team)

    members = session.exec(select(TeamMember).where(TeamMember.team_id == team.id)).all()

    try:
        send_team_status_email(team, list(members), update.status, update.feedback)
    except Exception as e:
        print(f"[Email] Failed to send status email: {e}")

    return TeamResponse.from_db(team, list(members))


def send_feedback(team_id: int, feedback: str, session: Session) -> TeamResponse:
    """Admin: send feedback comment to team without changing status."""
    team = session.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found.")

    team.admin_feedback = feedback
    team.updated_at = datetime.utcnow()
    session.add(team)
    session.commit()
    session.refresh(team)

    members = session.exec(select(TeamMember).where(TeamMember.team_id == team.id)).all()

    try:
        send_admin_feedback_email(team, list(members), feedback)
    except Exception as e:
        print(f"[Email] Failed to send feedback email: {e}")

    return TeamResponse.from_db(team, list(members))


def get_team_for_user(user_id: int, event_id: int, session: Session) -> TeamResponse | None:
    team = session.exec(
        select(Team).where(Team.lead_user_id == user_id, Team.event_id == event_id)
    ).first()
    if not team:
        return None
    members = session.exec(select(TeamMember).where(TeamMember.team_id == team.id)).all()
    return TeamResponse.from_db(team, list(members))
