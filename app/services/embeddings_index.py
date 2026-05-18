"""
embeddings_index.py
-------------------
Persistent submission embedding store — powers:

  #10 Cross-event plagiarism (search across past hackathons)
  #11 Semantic search over submissions ("anything using LangChain on healthcare?")
  #7  RAG-based judge assistant (find similar past decks)

Index = "compute the embedding for one submission and save it".
Search = "encode the query, brute-force cosine over saved vectors".

Brute-force scales fine to ~10k submissions on a laptop. When it stops
scaling, swap _search() for a FAISS or pgvector ANN call.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Iterable, Optional

from sqlmodel import Session, select

from app.core.config import settings
from app.core.logging import get_logger
from app.models.embedding import SubmissionEmbedding
from app.models.submission import Submission
from app.utils.database import engine

log = get_logger(__name__)

_model = None


def _load_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(settings.EMBED_MODEL)
    return _model


def _combined_text(s: Submission) -> str:
    ppt = (s.ppt_text or "")[:2500]
    transcript = (s.video_transcript or "")[:1500]
    return f"{s.team_name}\n\n{ppt}\n\n{transcript}".strip()


def _embed(text: str) -> list[float]:
    model = _load_model()
    vec = model.encode([text], convert_to_tensor=False, normalize_embeddings=True)[0]
    return [float(x) for x in vec]


def _cosine(a: Iterable[float], b: Iterable[float]) -> float:
    # Both are L2-normalized, so dot product == cosine similarity.
    return sum(x * y for x, y in zip(a, b))


# ─── Indexing ────────────────────────────────────────────────────────────────

def index_submission(submission_id: int) -> None:
    """Compute and save the combined embedding for one submission. Upserts."""
    with Session(engine) as session:
        sub = session.get(Submission, submission_id)
        if not sub or not (sub.ppt_text or sub.video_transcript):
            log.warning("embeddings_index.skip_no_content", submission_id=submission_id)
            return

        vec = _embed(_combined_text(sub))

        existing = session.exec(
            select(SubmissionEmbedding).where(SubmissionEmbedding.submission_id == submission_id)
        ).first()
        if existing:
            existing.vector_json = json.dumps(vec)
            existing.dim = len(vec)
            existing.event_name = sub.event_name
            existing.model_name = settings.EMBED_MODEL
            session.add(existing)
        else:
            session.add(SubmissionEmbedding(
                submission_id=submission_id,
                event_name=sub.event_name,
                kind="combined",
                model_name=settings.EMBED_MODEL,
                dim=len(vec),
                vector_json=json.dumps(vec),
            ))
        session.commit()
        log.info("embeddings_index.indexed", submission_id=submission_id, dim=len(vec))


# ─── Search ──────────────────────────────────────────────────────────────────

@dataclass
class SearchHit:
    submission_id: int
    event_name: str
    score: float


def search(query: str, *, top_k: int = 10, exclude_event: Optional[str] = None,
           only_event: Optional[str] = None) -> list[SearchHit]:
    """Semantic search across stored submission embeddings."""
    qvec = _embed(query)

    with Session(engine) as session:
        stmt = select(SubmissionEmbedding)
        if only_event:
            stmt = stmt.where(SubmissionEmbedding.event_name == only_event)
        elif exclude_event:
            stmt = stmt.where(SubmissionEmbedding.event_name != exclude_event)
        rows = session.exec(stmt).all()

    hits: list[SearchHit] = []
    for row in rows:
        try:
            vec = json.loads(row.vector_json)
        except json.JSONDecodeError:
            continue
        score = _cosine(qvec, vec)
        hits.append(SearchHit(submission_id=row.submission_id,
                              event_name=row.event_name, score=score))
    hits.sort(key=lambda h: h.score, reverse=True)
    return hits[:top_k]


def cross_event_matches(submission_id: int, *, top_k: int = 5,
                        min_score: float = 0.75) -> list[SearchHit]:
    """Find submissions in *other* events that resemble this one."""
    with Session(engine) as session:
        sub = session.get(Submission, submission_id)
        if not sub:
            return []
        own = session.exec(
            select(SubmissionEmbedding).where(SubmissionEmbedding.submission_id == submission_id)
        ).first()
        if own:
            qvec = json.loads(own.vector_json)
        else:
            qvec = _embed(_combined_text(sub))

        rows = session.exec(
            select(SubmissionEmbedding).where(SubmissionEmbedding.event_name != sub.event_name)
        ).all()

    hits: list[SearchHit] = []
    for row in rows:
        try:
            vec = json.loads(row.vector_json)
        except json.JSONDecodeError:
            continue
        score = _cosine(qvec, vec)
        if score >= min_score:
            hits.append(SearchHit(submission_id=row.submission_id,
                                  event_name=row.event_name, score=score))
    hits.sort(key=lambda h: h.score, reverse=True)
    return hits[:top_k]
