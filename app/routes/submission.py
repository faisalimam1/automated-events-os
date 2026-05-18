from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile
from sqlmodel import Session, select

from app.core.config import settings
from app.core.logging import get_logger
from app.core.queue import enqueue
from app.core.rate_limit import limiter
from app.core.uploads import validate_ppt, validate_video
from app.models.submission import Submission, SubmissionResponse
from app.services import audit_service
from app.services.extraction_service import run_extraction
from app.services.orchestrator import orchestrator
from app.services.submission_service import save_submission
from app.utils.database import get_session

router = APIRouter()
log = get_logger(__name__)


@router.post("/submit", response_model=SubmissionResponse)
@limiter.limit(settings.RATE_LIMIT_SUBMIT)
async def submit(
    request: Request,
    background_tasks: BackgroundTasks,
    team_name: str = Form(...),
    team_email: str = Form(...),
    event_name: str = Form(...),
    ppt_file: UploadFile = File(...),
    video_file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    """
    Accept a team's event submission (PPT + video).

    Files are validated for size + magic bytes before being written.
    Extraction is dispatched to the background queue (arq if REDIS_URL
    is set, otherwise inline asyncio).
    """
    validate_ppt(ppt_file)
    validate_video(video_file)

    submission = save_submission(
        team_name=team_name,
        team_email=team_email,
        event_name=event_name,
        ppt_file=ppt_file,
        video_file=video_file,
        session=session,
    )

    orchestrator.dispatch_submission_received(submission)

    if settings.REDIS_URL:
        await enqueue("run_extraction", submission_id=submission.id)
    else:
        # Dev path — keep the original BackgroundTask behavior.
        background_tasks.add_task(run_extraction, submission.id)

    audit_service.record(
        action="submission.created",
        target_type="submission", target_id=submission.id,
        request_id=getattr(request.state, "request_id", None),
        payload={"team": submission.team_name, "event": submission.event_name},
    )

    return submission


@router.get("/submissions", response_model=list[SubmissionResponse])
def list_submissions(session: Session = Depends(get_session)):
    """List all submissions."""
    return session.exec(select(Submission)).all()


@router.get("/submissions/{submission_id}", response_model=SubmissionResponse)
def get_submission(submission_id: int, session: Session = Depends(get_session)):
    """Get a single submission by ID. Poll this to check extraction status."""
    submission = session.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    return submission
