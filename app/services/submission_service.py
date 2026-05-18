"""
submission_service.py
---------------------
Handles team submission persistence.

File bytes go through the storage abstraction in app.core.storage —
local disk by default, Supabase Storage when STORAGE_BACKEND=supabase.
The DB just records the path/key returned by the backend.
"""

import re
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlmodel import Session

from app.core.storage import get_storage
from app.models.submission import Submission

# Format whitelist — magic-byte validation already happened in app.core.uploads,
# this is the second-pass guard against weird extensions.
ALLOWED_PPT_EXTENSIONS = {".ppt", ".pptx"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


def _safe_folder_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "team"


def save_submission(
    team_name: str,
    team_email: str,
    event_name: str,
    ppt_file: UploadFile,
    video_file: UploadFile,
    session: Session,
) -> Submission:
    """
    Persist a submission. Returns the saved Submission row.

    Files are stored via get_storage() — the returned ppt_path/video_path
    is either a real path (local backend) or a "supabase://..." URI.
    """
    ppt_ext = Path(ppt_file.filename or "").suffix.lower()
    video_ext = Path(video_file.filename or "").suffix.lower()

    if ppt_ext not in ALLOWED_PPT_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Invalid PPT extension: {ppt_ext}")
    if video_ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Invalid video extension: {video_ext}")

    storage = get_storage()
    folder = _safe_folder_name(team_name)

    ppt_path = storage.save(upload=ppt_file, key=f"{folder}/{ppt_file.filename}")
    video_path = storage.save(upload=video_file, key=f"{folder}/{video_file.filename}")

    submission = Submission(
        team_name=team_name,
        team_email=team_email,
        event_name=event_name,
        ppt_path=ppt_path,
        video_path=video_path,
        status="received",
    )
    session.add(submission)
    session.commit()
    session.refresh(submission)
    return submission
