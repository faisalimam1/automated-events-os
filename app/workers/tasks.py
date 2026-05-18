"""
tasks.py
--------
Task definitions registered with the queue. Imported at app + worker start.

Each task is small: it loads the work, runs the service function, and
pushes status updates via the status_bus so WebSocket subscribers get
real-time updates.
"""
from __future__ import annotations

import asyncio
from typing import Any

from app.core.logging import get_logger
from app.core.queue import task
from app.services.status_bus import publish_status

log = get_logger(__name__)


# ─── Extraction ─────────────────────────────────────────────────────────────

@task("run_extraction")
def run_extraction_task(submission_id: int) -> dict[str, Any]:
    from app.services.extraction_service import run_extraction
    asyncio.run(publish_status(submission_id, status="extracting"))
    run_extraction(submission_id)
    return {"submission_id": submission_id, "ok": True}


# ─── Evaluation (rerun on demand) ───────────────────────────────────────────

@task("run_evaluation")
def run_evaluation_task(submission_id: int) -> dict[str, Any]:
    from app.services.evaluation_agent import evaluate_submission
    asyncio.run(publish_status(submission_id, status="evaluating"))
    evaluate_submission(submission_id)
    asyncio.run(publish_status(submission_id, status="evaluated"))
    return {"submission_id": submission_id, "ok": True}


# ─── Similarity (event-wide) ────────────────────────────────────────────────

@task("run_similarity")
def run_similarity_task(event_name: str) -> dict[str, Any]:
    from app.services.similarity import compute_similarity_for_event
    compute_similarity_for_event(event_name)
    return {"event": event_name, "ok": True}


# ─── Index a submission for cross-event search (#10, #11) ───────────────────

@task("index_submission")
def index_submission_task(submission_id: int) -> dict[str, Any]:
    from app.services.embeddings_index import index_submission
    index_submission(submission_id)
    return {"submission_id": submission_id, "ok": True}
