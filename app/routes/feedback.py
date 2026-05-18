"""
feedback.py (route)
-------------------
Participant-facing feedback after evaluation. Teams see AI reasoning +
judge notes for their own submission only.

  GET  /api/v1/feedback/my/{submission_id}     applicant: their own
  POST /api/v1/feedback/send/{submission_id}   admin: email full summary to team
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.core.config import settings
from app.models.evaluation import EvaluationResponse, EvaluationResult
from app.models.submission import Submission
from app.models.user import User
from app.services.auth_service import get_current_user, require_admin
from app.services.email_service import send_participant_feedback_email
from app.utils.database import get_session

router = APIRouter(prefix="/api/v1/feedback", tags=["Participant Feedback"])


@router.get("/my/{submission_id}", response_model=EvaluationResponse)
def my_feedback(
    submission_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    submission = session.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found.")
    if submission.user_id and submission.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not your submission.")
    eval_row = session.exec(
        select(EvaluationResult).where(EvaluationResult.submission_id == submission_id)
    ).first()
    if not eval_row:
        raise HTTPException(status_code=404, detail="Evaluation not ready yet.")
    return EvaluationResponse.from_db(eval_row)


@router.post("/send/{submission_id}")
def email_feedback(
    submission_id: int,
    _admin = Depends(require_admin),
    session: Session = Depends(get_session),
):
    submission = session.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found.")
    eval_row = session.exec(
        select(EvaluationResult).where(EvaluationResult.submission_id == submission_id)
    ).first()
    if not eval_row:
        raise HTTPException(status_code=400, detail="Evaluation not yet available.")

    summary = (
        f"Final score: {eval_row.final_score}/100\n\n"
        f"{eval_row.overall_feedback}"
    )
    dashboard_link = f"{settings.APP_BASE_URL}/applicant/feedback/{submission_id}"
    send_participant_feedback_email(
        team_name=submission.team_name,
        emails=[submission.team_email],
        summary=summary,
        dashboard_link=dashboard_link,
    )
    return {"status": "sent", "to": submission.team_email}
