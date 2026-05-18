"""
orchestrator.py (routes)
------------------------
Pipeline status and manual control endpoints.
Primarily consumed by the admin dashboard.

Endpoints:
  GET  /api/v1/pipeline/{submission_id}        → Full status snapshot for one submission
  GET  /api/v1/pipeline/event/{event_name}     → Status of all submissions in an event
  POST /api/v1/pipeline/run/{submission_id}    → Manually trigger/resume pipeline
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.orchestrator import orchestrator, PipelineStatus

router = APIRouter()


# Pydantic wrapper so FastAPI can serialize the dataclass
class PipelineStatusResponse(BaseModel):
    submission_id: int
    team_name: str
    team_email: str
    event_name: str
    submission_status: str
    stage: str
    submitted_at: str
    extracted_at: str | None
    has_evaluation: bool
    final_score: float | None
    evaluated_at: str | None
    similarity_verdict: str | None

    @classmethod
    def from_status(cls, s: PipelineStatus) -> "PipelineStatusResponse":
        return cls(
            submission_id=s.submission_id,
            team_name=s.team_name,
            team_email=s.team_email,
            event_name=s.event_name,
            submission_status=s.submission_status,
            stage=s.stage,
            submitted_at=s.submitted_at.isoformat(),
            extracted_at=s.extracted_at.isoformat() if s.extracted_at else None,
            has_evaluation=s.has_evaluation,
            final_score=s.final_score,
            evaluated_at=s.evaluated_at.isoformat() if s.evaluated_at else None,
            similarity_verdict=s.similarity_verdict,
        )


class RunPipelineResponse(BaseModel):
    submission_id: int
    message: str


@router.get("/pipeline/event/{event_name}", response_model=list[PipelineStatusResponse])
def get_event_pipeline_status(event_name: str):
    """
    Get pipeline status for all submissions in an event.

    Returns one entry per team, sorted by final_score descending
    (evaluated teams first, then pending ones).
    Designed for the admin dashboard leaderboard view.
    """
    statuses = orchestrator.get_event_status(event_name)

    if not statuses:
        raise HTTPException(
            status_code=404,
            detail=f"No submissions found for event '{event_name}'."
        )

    # Evaluated teams first, sorted by score desc; pending teams at the bottom
    def sort_key(s: PipelineStatus):
        return (0 if s.final_score is not None else 1, -(s.final_score or 0))

    return [
        PipelineStatusResponse.from_status(s)
        for s in sorted(statuses, key=sort_key)
    ]


@router.get("/pipeline/{submission_id}", response_model=PipelineStatusResponse)
def get_submission_pipeline_status(submission_id: int):
    """
    Get full pipeline status for a single submission.

    Poll this endpoint to track progress:
      received → extracting → extracted → evaluated
    """
    status = orchestrator.get_submission_status(submission_id)
    if not status:
        raise HTTPException(status_code=404, detail=f"Submission {submission_id} not found.")
    return PipelineStatusResponse.from_status(status)


@router.post("/pipeline/run/{submission_id}", response_model=RunPipelineResponse)
def run_pipeline(submission_id: int):
    """
    Manually trigger or resume the pipeline for a submission.

    Use this to:
      - Recover from extraction_failed or evaluation_failed
      - Re-run evaluation after a content fix
      - Test the pipeline without re-uploading files

    The orchestrator detects the current state and runs only what's needed.
    """
    message = orchestrator.run_pipeline(submission_id)
    return RunPipelineResponse(submission_id=submission_id, message=message)
