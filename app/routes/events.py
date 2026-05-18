"""
events.py (routes)
------------------
Event management — admin only except GET active event.

GET  /events/active           → public: get the active event
GET  /events                  → admin: list all events
POST /events                  → admin: create event
PUT  /events/{id}/timeline    → admin: update timeline deadlines
PATCH /events/{id}/activate   → admin: set as active event
"""
import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.utils.database import get_session
from app.services.auth_service import get_current_user, require_admin
from app.models.event import Event, EventCreate, EventResponse, EventTimeline
from app.models.user import User

router = APIRouter(prefix="/api/v1/events", tags=["Events"])


@router.get("/active", response_model=EventResponse)
def get_active_event(session: Session = Depends(get_session)):
    event = session.exec(select(Event).where(Event.is_active == True)).first()
    if not event:
        raise HTTPException(status_code=404, detail="No active event found.")
    return EventResponse.from_db(event)


@router.get("", response_model=list[EventResponse])
def list_events(
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    events = session.exec(select(Event)).all()
    return [EventResponse.from_db(e) for e in events]


@router.post("", response_model=EventResponse)
def create_event(
    payload: EventCreate,
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    timeline = {}
    if payload.timeline:
        timeline = payload.timeline.model_dump(exclude_none=True)

    event = Event(
        name=payload.name,
        year=payload.year,
        description=payload.description,
        timeline_json=json.dumps(timeline),
        is_active=False,
    )
    session.add(event)
    session.commit()
    session.refresh(event)
    return EventResponse.from_db(event)


@router.put("/{event_id}/timeline", response_model=EventResponse)
def update_timeline(
    event_id: int,
    timeline: EventTimeline,
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found.")

    existing = json.loads(event.timeline_json or "{}")
    updated = {**existing, **timeline.model_dump(exclude_none=True)}
    event.timeline_json = json.dumps(updated)
    event.updated_at = datetime.utcnow()
    session.add(event)
    session.commit()
    session.refresh(event)
    return EventResponse.from_db(event)


@router.patch("/{event_id}/activate", response_model=EventResponse)
def activate_event(
    event_id: int,
    _: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    # Deactivate all events first
    all_events = session.exec(select(Event)).all()
    for e in all_events:
        e.is_active = False
        session.add(e)

    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found.")
    event.is_active = True
    event.updated_at = datetime.utcnow()
    session.add(event)
    session.commit()
    session.refresh(event)
    return EventResponse.from_db(event)
