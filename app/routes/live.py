"""
live.py (route)
---------------
Live submission status: WebSocket and Server-Sent Events.

  WS  /api/v1/live/submission/{id}/ws
  SSE /api/v1/live/submission/{id}/sse

Both stream the same JSON payloads as they are published by the
extraction / evaluation pipeline. Replaces the 5-second polling
loop in TrackSubmission.jsx.
"""

import asyncio
from typing import AsyncIterator

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sse_starlette.sse import EventSourceResponse
from sqlmodel import Session

from app.models.submission import Submission
from app.services.status_bus import subscribe, unsubscribe
from app.utils.database import get_session

router = APIRouter(prefix="/api/v1/live", tags=["Live"])


def _snapshot(submission_id: int, session: Session) -> dict:
    s = session.get(Submission, submission_id)
    if not s:
        return {"submission_id": submission_id, "status": "not_found"}
    return {
        "submission_id": s.id,
        "status": s.status,
        "team_name": s.team_name,
        "event_name": s.event_name,
        "extracted_at": s.extracted_at.isoformat() if s.extracted_at else None,
    }


@router.websocket("/submission/{submission_id}/ws")
async def submission_ws(websocket: WebSocket, submission_id: int):
    await websocket.accept()
    # Send a snapshot immediately so clients don't see a blank screen.
    with Session(websocket.app.state._engine) as session:  # type: ignore[attr-defined]
        snapshot = _snapshot(submission_id, session)
    await websocket.send_json(snapshot)

    q = await subscribe(submission_id)
    try:
        while True:
            try:
                msg = await asyncio.wait_for(q.get(), timeout=30.0)
                await websocket.send_text(msg)
            except asyncio.TimeoutError:
                # Heartbeat — keeps proxies from killing the connection.
                await websocket.send_json({"submission_id": submission_id, "heartbeat": True})
    except WebSocketDisconnect:
        return
    finally:
        await unsubscribe(submission_id, q)


@router.get("/submission/{submission_id}/sse")
async def submission_sse(submission_id: int, session: Session = Depends(get_session)):
    snapshot = _snapshot(submission_id, session)
    q = await subscribe(submission_id)

    async def event_source() -> AsyncIterator[dict]:
        try:
            yield {"event": "snapshot", "data": __import__("json").dumps(snapshot)}
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=30.0)
                    yield {"event": "status", "data": msg}
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": "{}"}
        finally:
            await unsubscribe(submission_id, q)

    return EventSourceResponse(event_source())
