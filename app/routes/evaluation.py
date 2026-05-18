"""
evaluation.py (routes)
----------------------
API endpoints for evaluation results and judge overrides.

Endpoints:
  GET  /api/v1/evaluations/{submission_id}   → Get evaluation for a submission
  GET  /api/v1/evaluations                   → List all evaluations (admin)
  PATCH /api/v1/evaluations/{submission_id}  → Override scores (judge)

Override logic:
  - Judge sends only the fields they want to change
  - Final score is recomputed using effective scores (override if set, else AI)
  - Override metadata (who, when) is recorded
"""

import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from app.models.evaluation import EvaluationResponse, EvaluationResult, ScoreOverrideRequest
from app.models.user import User
from app.services import audit_service
from app.services.auth_service import require_judge_or_admin
from app.utils.database import get_session

router = APIRouter()


def _recompute_final_score(e: EvaluationResult) -> float:
    """
    Recompute final score using effective scores (override if set, else AI).
    Applies the existing rule_adjustment on top.
    """
    effective_scores = [
        e.override_innovation            if e.override_innovation is not None            else e.ai_innovation,
        e.override_problem_solution_fit  if e.override_problem_solution_fit is not None  else e.ai_problem_solution_fit,
        e.override_technical_depth       if e.override_technical_depth is not None       else e.ai_technical_depth,
        e.override_presentation_clarity  if e.override_presentation_clarity is not None  else e.ai_presentation_clarity,
        e.override_feasibility_impact    if e.override_feasibility_impact is not None    else e.ai_feasibility_impact,
        e.override_demo_quality          if e.override_demo_quality is not None          else e.ai_demo_quality,
    ]
    total = sum(effective_scores)
    normalized = (total / 60) * 100
    return round(max(0.0, min(100.0, normalized + e.rule_adjustment)), 1)


@router.get("/evaluations", response_model=list[EvaluationResponse])
def list_evaluations(session: Session = Depends(get_session)):
    """List all evaluations. Intended for the admin dashboard."""
    results = session.exec(select(EvaluationResult)).all()
    return [EvaluationResponse.from_db(e) for e in results]


@router.get("/evaluations/{submission_id}", response_model=EvaluationResponse)
def get_evaluation(submission_id: int, session: Session = Depends(get_session)):
    """Get the evaluation result for a specific submission."""
    result = session.exec(
        select(EvaluationResult).where(EvaluationResult.submission_id == submission_id)
    ).first()

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No evaluation found for submission {submission_id}. "
                   "It may still be processing — check /api/v1/submissions/{submission_id} for status."
        )

    return EvaluationResponse.from_db(result)


@router.patch("/evaluations/{submission_id}", response_model=EvaluationResponse)
def override_scores(
    submission_id: int,
    payload: ScoreOverrideRequest,
    request: Request,
    user: User = Depends(require_judge_or_admin),
    session: Session = Depends(get_session),
):
    """
    Allow a judge to override one or more AI scores.

    Only include fields you want to override — others remain unchanged.
    Final score is automatically recomputed after overrides are applied.

    Example request body:
      {
        "override_technical_depth": 9,
        "override_innovation": 7,
        "overridden_by": "Judge Sarah"
      }
    """
    result = session.exec(
        select(EvaluationResult).where(EvaluationResult.submission_id == submission_id)
    ).first()

    if not result:
        raise HTTPException(status_code=404, detail=f"Evaluation for submission {submission_id} not found.")

    # Apply only the fields the judge provided (ignore None fields)
    override_fields = {
        "override_innovation":           payload.override_innovation,
        "override_problem_solution_fit": payload.override_problem_solution_fit,
        "override_technical_depth":      payload.override_technical_depth,
        "override_presentation_clarity": payload.override_presentation_clarity,
        "override_feasibility_impact":   payload.override_feasibility_impact,
        "override_demo_quality":         payload.override_demo_quality,
    }

    changed = False
    for field, value in override_fields.items():
        if value is not None:
            setattr(result, field, value)
            changed = True

    if not changed:
        raise HTTPException(status_code=400, detail="No override values provided.")

    # Record who overrode and when
    result.overridden_by = payload.overridden_by or user.name or user.email
    result.overridden_at = datetime.utcnow()

    # Recompute final score with new effective scores
    before_score = result.final_score
    result.final_score = _recompute_final_score(result)

    session.add(result)
    session.commit()
    session.refresh(result)

    audit_service.record(
        action="evaluation.override",
        actor_user_id=user.id, actor_email=user.email,
        target_type="submission", target_id=submission_id,
        request_id=getattr(request.state, "request_id", None),
        payload={
            "changed_fields": [k for k, v in override_fields.items() if v is not None],
            "before_score": before_score,
            "after_score": result.final_score,
        },
    )

    return EvaluationResponse.from_db(result)
