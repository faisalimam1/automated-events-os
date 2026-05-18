"""
search.py (route)
-----------------
Semantic search over indexed submissions, and cross-event match lookup.

  GET  /api/v1/search?q=<query>&top_k=10        — admin/judge
  GET  /api/v1/search/cross/{submission_id}     — admin/judge
"""

from fastapi import APIRouter, Depends, Query

from app.services import embeddings_index
from app.services.auth_service import require_judge_or_admin

router = APIRouter(prefix="/api/v1/search", tags=["Search"])


@router.get("/")
def search(
    q: str = Query(..., min_length=2),
    top_k: int = Query(10, ge=1, le=50),
    exclude_event: str | None = None,
    only_event: str | None = None,
    _user = Depends(require_judge_or_admin),
):
    hits = embeddings_index.search(q, top_k=top_k, exclude_event=exclude_event, only_event=only_event)
    return [h.__dict__ for h in hits]


@router.get("/cross/{submission_id}")
def cross_event(
    submission_id: int,
    top_k: int = Query(5, ge=1, le=20),
    min_score: float = Query(0.75, ge=0.0, le=1.0),
    _user = Depends(require_judge_or_admin),
):
    hits = embeddings_index.cross_event_matches(submission_id, top_k=top_k, min_score=min_score)
    return [h.__dict__ for h in hits]
