"""
team.py
-------
Team and TeamMember models.

Rules enforced at service layer:
  - Max 5 members
  - At least 1 male member
  - At least ceil(size/2) female members (50% minimum)
  - No duplicate emails across members
  - Once locked (after review page submit) → no edits allowed

Status flow:
  draft → pending_review → approved | rejected
"""
import math
from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from pydantic import BaseModel, EmailStr


class Team(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(index=True)
    lead_user_id: int = Field(index=True)    # FK to User
    team_name: str
    project_title: Optional[str] = Field(default=None)
    project_description: Optional[str] = Field(default=None)
    status: str = Field(default="draft")     # draft | pending_review | approved | rejected
    admin_feedback: Optional[str] = Field(default=None)
    locked_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TeamMember(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    team_id: int = Field(index=True)
    name: str
    email: str
    phone: str
    usn: str                               # College Roll / USN
    branch: str
    semester: int
    gender: str                            # Male | Female | Other
    is_lead: bool = Field(default=False)


# ── Pydantic schemas ──────────────────────────────────────────────────────────

class TeamMemberInput(BaseModel):
    name: str
    email: str
    phone: str
    usn: str
    branch: str
    semester: int
    gender: str   # "Male" | "Female" | "Other"


class TeamRegisterRequest(BaseModel):
    team_name: str
    project_title: Optional[str] = None
    project_description: Optional[str] = None
    members: list[TeamMemberInput]


class TeamMemberResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    usn: str
    branch: str
    semester: int
    gender: str
    is_lead: bool


class TeamResponse(BaseModel):
    id: int
    event_id: int
    team_name: str
    project_title: Optional[str]
    project_description: Optional[str]
    status: str
    admin_feedback: Optional[str]
    locked_at: Optional[str]
    created_at: str
    members: list[TeamMemberResponse]

    @classmethod
    def from_db(cls, team: Team, members: list[TeamMember]) -> "TeamResponse":
        return cls(
            id=team.id,
            event_id=team.event_id,
            team_name=team.team_name,
            project_title=team.project_title,
            project_description=team.project_description,
            status=team.status,
            admin_feedback=team.admin_feedback,
            locked_at=team.locked_at.isoformat() if team.locked_at else None,
            created_at=team.created_at.isoformat(),
            members=[
                TeamMemberResponse(
                    id=m.id, name=m.name, email=m.email, phone=m.phone,
                    usn=m.usn, branch=m.branch, semester=m.semester,
                    gender=m.gender, is_lead=m.is_lead,
                )
                for m in members
            ],
        )


class AdminFeedbackRequest(BaseModel):
    feedback: str

class TeamStatusUpdate(BaseModel):
    status: str   # approved | rejected
    feedback: Optional[str] = None
