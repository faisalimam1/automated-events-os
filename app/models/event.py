"""
event.py
--------
Event DB model. Each Girl Geeks edition (2026, 2027...) is one Event.
Timeline is stored as JSON string with stage datetimes.
Only one event can be active at a time.

Timeline JSON structure:
{
  "registration_open":  "2026-01-01T00:00:00",
  "registration_close": "2026-02-28T23:59:59",
  "submission_open":    "2026-03-01T00:00:00",
  "submission_close":   "2026-04-30T23:59:59",
  "results_date":       "2026-05-15T00:00:00"
}
"""
import json
from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from pydantic import BaseModel


class Event(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str                          # e.g. "Girl Geeks 2026"
    year: int
    description: Optional[str] = Field(default=None)
    is_active: bool = Field(default=False)
    timeline_json: str = Field(default="{}")  # JSON string
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class EventTimeline(BaseModel):
    registration_open: Optional[str] = None
    registration_close: Optional[str] = None
    submission_open: Optional[str] = None
    submission_close: Optional[str] = None
    results_date: Optional[str] = None


class EventCreate(BaseModel):
    name: str
    year: int
    description: Optional[str] = None
    timeline: Optional[EventTimeline] = None


class EventResponse(BaseModel):
    id: int
    name: str
    year: int
    description: Optional[str]
    is_active: bool
    timeline: dict
    created_at: str
    updated_at: str

    @classmethod
    def from_db(cls, e: Event) -> "EventResponse":
        return cls(
            id=e.id,
            name=e.name,
            year=e.year,
            description=e.description,
            is_active=e.is_active,
            timeline=json.loads(e.timeline_json or "{}"),
            created_at=e.created_at.isoformat(),
            updated_at=e.updated_at.isoformat(),
        )
