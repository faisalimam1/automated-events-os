"""
status_bus.py
-------------
In-process pub/sub for submission status updates. Subscribers are
asyncio.Queues — one per WebSocket / SSE client.

For a multi-worker deployment, swap _broadcast() for a Redis pub/sub
publish call; the WS handler then subscribes to that channel.
"""
from __future__ import annotations

import asyncio
import json
import time
from collections import defaultdict
from typing import Any

from app.core.logging import get_logger

log = get_logger(__name__)

# submission_id -> set of subscriber queues
_subscribers: dict[int, set[asyncio.Queue]] = defaultdict(set)
_lock = asyncio.Lock()


async def subscribe(submission_id: int) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=64)
    async with _lock:
        _subscribers[submission_id].add(q)
    return q


async def unsubscribe(submission_id: int, q: asyncio.Queue) -> None:
    async with _lock:
        _subscribers[submission_id].discard(q)
        if not _subscribers[submission_id]:
            _subscribers.pop(submission_id, None)


async def publish_status(submission_id: int, **fields: Any) -> None:
    """
    Publish a status update for a submission. Always includes a ts.
    Drops messages for subscribers that can't keep up (full queues).
    """
    payload = {"submission_id": submission_id, "ts": time.time(), **fields}
    text = json.dumps(payload, default=str)
    async with _lock:
        subs = list(_subscribers.get(submission_id, set()))
    for q in subs:
        try:
            q.put_nowait(text)
        except asyncio.QueueFull:
            log.warning("status_bus.dropped", submission_id=submission_id)
