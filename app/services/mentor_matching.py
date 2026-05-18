"""
mentor_matching.py
------------------
Rank registered mentors by skill/topic overlap with a team's project.

Match strategy: embed the team's project title + description, embed each
mentor's bio + skills, return top-k by cosine similarity. Mentors must
have role=mentor and a non-empty bio/skills profile.

Why embeddings? Lets us match "React/TypeScript/Tailwind" mentor against
a team that wrote "Next.js front-end" without anyone listing the same
literal keyword.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

from sqlmodel import Session, select

from app.core.logging import get_logger
from app.models.team import Team
from app.models.user import ROLE_MENTOR, User
from app.services.embeddings_index import _embed, _cosine  # reuse helpers

log = get_logger(__name__)


@dataclass
class MentorMatch:
    user_id: int
    name: str
    email: str
    score: float
    bio: Optional[str]
    skills: Optional[list[str]]


def _mentor_profile_text(user: User) -> str:
    pieces = [user.name or "", user.bio or ""]
    if user.skills_json:
        try:
            skills = json.loads(user.skills_json)
            if isinstance(skills, list):
                pieces.append(" ".join(map(str, skills)))
        except json.JSONDecodeError:
            pieces.append(user.skills_json)
    return "\n".join(p for p in pieces if p).strip()


def _team_text(team: Team) -> str:
    return f"{team.project_title or ''}\n\n{team.project_description or ''}".strip()


def match_mentors(team_id: int, *, top_k: int = 3, session: Optional[Session] = None) -> list[MentorMatch]:
    own_session = session is None
    if own_session:
        from app.utils.database import engine
        session = Session(engine)
    try:
        team = session.get(Team, team_id)
        if not team:
            return []
        team_text = _team_text(team)
        if not team_text:
            return []

        mentors = session.exec(select(User).where(User.role == ROLE_MENTOR)).all()
        candidates = [m for m in mentors if _mentor_profile_text(m)]
        if not candidates:
            return []

        team_vec = _embed(team_text)

        ranked: list[MentorMatch] = []
        for mentor in candidates:
            mvec = _embed(_mentor_profile_text(mentor))
            score = _cosine(team_vec, mvec)
            skills: Optional[list[str]] = None
            if mentor.skills_json:
                try:
                    parsed = json.loads(mentor.skills_json)
                    if isinstance(parsed, list):
                        skills = parsed
                except json.JSONDecodeError:
                    pass
            ranked.append(MentorMatch(
                user_id=mentor.id, name=mentor.name, email=mentor.email,
                score=score, bio=mentor.bio, skills=skills,
            ))
        ranked.sort(key=lambda m: m.score, reverse=True)
        return ranked[:top_k]
    finally:
        if own_session:
            session.close()
