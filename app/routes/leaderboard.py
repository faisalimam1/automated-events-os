"""
leaderboard.py (route)
----------------------
Public read-only leaderboard for the event-day reveal screen, plus an
admin-controlled freeze toggle so scores don't shift during announcement.

  GET   /api/v1/leaderboard/{event_name}                public
  POST  /api/v1/leaderboard/{event_name}/freeze         admin
  POST  /api/v1/leaderboard/{event_name}/unfreeze       admin

Freeze is process-local memory — sufficient for a 60-second reveal.
For multi-worker deployments push this into Redis or a DB flag.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.models.evaluation import EvaluationResult
from app.models.submission import Submission
from app.services.auth_service import require_admin
from app.utils.database import get_session

router = APIRouter(prefix="/api/v1/leaderboard", tags=["Leaderboard"])

# event_name -> snapshot list (frozen for reveal moment)
_FROZEN: dict[str, list[dict]] = {}


def _snapshot(event_name: str, session: Session) -> list[dict]:
    submissions = session.exec(
        select(Submission).where(Submission.event_name == event_name)
    ).all()
    sub_by_id = {s.id: s for s in submissions}
    if not sub_by_id:
        return []
    evals = session.exec(
        select(EvaluationResult).where(EvaluationResult.submission_id.in_(list(sub_by_id.keys())))
    ).all()
    rows = []
    for e in evals:
        s = sub_by_id.get(e.submission_id)
        if not s:
            continue
        rows.append({
            "submission_id": s.id,
            "team_name": s.team_name,
            "event_name": s.event_name,
            "final_score": e.final_score,
            "needs_review": getattr(e, "needs_review", False),
        })
    rows.sort(key=lambda r: r["final_score"], reverse=True)
    for i, r in enumerate(rows, start=1):
        r["rank"] = i
    return rows


@router.get("/{event_name}")
def get_leaderboard(event_name: str, session: Session = Depends(get_session)):
    frozen = _FROZEN.get(event_name)
    if frozen is not None:
        return {"event": event_name, "frozen": True, "entries": frozen}
    return {"event": event_name, "frozen": False, "entries": _snapshot(event_name, session)}


@router.post("/{event_name}/freeze")
def freeze(event_name: str, _admin = Depends(require_admin), session: Session = Depends(get_session)):
    _FROZEN[event_name] = _snapshot(event_name, session)
    return {"event": event_name, "frozen": True, "count": len(_FROZEN[event_name])}


@router.post("/{event_name}/unfreeze")
def unfreeze(event_name: str, _admin = Depends(require_admin)):
    if event_name not in _FROZEN:
        raise HTTPException(status_code=404, detail="Not frozen.")
    del _FROZEN[event_name]
    return {"event": event_name, "frozen": False}
