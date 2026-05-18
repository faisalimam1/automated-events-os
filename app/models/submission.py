"""
submission.py
-------------
SQLModel class that serves as both:
  - A database table (via table=True)
  - A Pydantic response model for the API

Fields with defaults are optional at insert time.
The `id` field is auto-assigned by SQLite.
"""

from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class Submission(SQLModel, table=True):
    """Represents a team's event submission stored in the database."""

    id: Optional[int] = Field(default=None, primary_key=True)

    # Team info
    team_name: str = Field(index=True)
    team_email: str
    event_name: str

    # File paths on disk (not the files themselves)
    ppt_path: Optional[str] = Field(default=None)
    video_path: Optional[str] = Field(default=None)

    # Extracted content — populated by extraction_service after processing
    ppt_text: Optional[str] = Field(default=None)       # text from all slides
    video_transcript: Optional[str] = Field(default=None)  # whisper transcription
    diarization_json: Optional[str] = Field(default=None)  # JSON-encoded per-speaker timing

    team_id: Optional[int] = Field(default=None, index=True)
    user_id: Optional[int] = Field(default=None, index=True)

    # Submission status
    status: str = Field(default="received")   # received | extracting | extracted | evaluated

    # Timestamps
    submitted_at: datetime = Field(default_factory=datetime.utcnow)
    extracted_at: Optional[datetime] = Field(default=None)


class SubmissionResponse(SQLModel):
    """What the API returns after a successful submission."""
    id: int
    team_name: str
    team_email: str
    event_name: str
    ppt_path: Optional[str]
    video_path: Optional[str]
    ppt_text: Optional[str]
    video_transcript: Optional[str]
    team_id: Optional[int]
    user_id: Optional[int]
    status: str
    submitted_at: datetime
    extracted_at: Optional[datetime]
