"""
rag.py (route)
--------------
Judge assistant: precedent-based help for evaluating a submission.

  GET /api/v1/rag/precedents/{submission_id}   — admin/judge
"""

from fastapi import APIRouter, Depends, Query

from app.services.auth_service import require_judge_or_admin
from app.services.rag_assistant import summarize_for_judge

router = APIRouter(prefix="/api/v1/rag", tags=["Judge Assistant"])


@router.get("/precedents/{submission_id}")
def precedents(
    submission_id: int,
    top_k: int = Query(5, ge=1, le=15),
    _user = Depends(require_judge_or_admin),
):
    return summarize_for_judge(submission_id, top_k=top_k)
