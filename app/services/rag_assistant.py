"""
rag_assistant.py
----------------
Retrieval-augmented help for judges. Given a submission, find the
top-k semantically similar past submissions and summarize how they
scored — gives the judge precedent without making them re-read decks.

Pipeline:
  1. Pull current submission text → query embedding
  2. embeddings_index.search() across past submissions
  3. Load EvaluationResult for each hit
  4. Ask the LLM to summarize "given these precedents, here's how
     this submission compares" — in 4–6 bullet points.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sqlmodel import Session, select

from app.core.config import settings
from app.core.logging import get_logger
from app.models.evaluation import EvaluationResult
from app.models.submission import Submission
from app.services import embeddings_index
from app.utils.database import engine

log = get_logger(__name__)


@dataclass
class Precedent:
    submission_id: int
    team_name: str
    event_name: str
    score: float          # similarity score
    final_score: Optional[float]
    overall_feedback: Optional[str]


def gather_precedents(submission_id: int, *, top_k: int = 5) -> list[Precedent]:
    with Session(engine) as session:
        current = session.get(Submission, submission_id)
        if not current:
            return []

    hits = embeddings_index.cross_event_matches(submission_id, top_k=top_k, min_score=0.55)
    precedents: list[Precedent] = []

    with Session(engine) as session:
        for hit in hits:
            sub = session.get(Submission, hit.submission_id)
            if not sub:
                continue
            eval_row = session.exec(
                select(EvaluationResult).where(EvaluationResult.submission_id == hit.submission_id)
            ).first()
            precedents.append(Precedent(
                submission_id=sub.id,
                team_name=sub.team_name,
                event_name=sub.event_name,
                score=hit.score,
                final_score=eval_row.final_score if eval_row else None,
                overall_feedback=eval_row.overall_feedback if eval_row else None,
            ))
    return precedents


def summarize_for_judge(submission_id: int, *, top_k: int = 5) -> dict:
    precedents = gather_precedents(submission_id, top_k=top_k)
    if not precedents:
        return {"precedents": [], "summary": "No similar past submissions found yet."}

    if not settings.GROQ_API_KEY:
        return {
            "precedents": [p.__dict__ for p in precedents],
            "summary": "LLM summary unavailable (GROQ_API_KEY not set).",
        }

    from groq import Groq

    bullets = "\n".join(
        f"- {p.team_name} ({p.event_name}) — similarity {p.score:.2f}, "
        f"final {p.final_score if p.final_score is not None else 'N/A'}; "
        f"{(p.overall_feedback or '')[:200]}"
        for p in precedents
    )
    prompt = (
        "You are helping a hackathon judge calibrate. Below are past submissions "
        "that are semantically similar to the one currently under review. "
        "In 4–6 bullets, summarize what these precedents suggest: typical scoring range, "
        "common strengths, common pitfalls. Be specific, not generic.\n\n"
        f"{bullets}"
    )

    try:
        client = Groq(api_key=settings.GROQ_API_KEY)
        resp = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=500,
        )
        summary = resp.choices[0].message.content.strip()
    except Exception as exc:
        log.error("rag_assistant.summarize_failed", error=str(exc))
        summary = "LLM summary failed; raw precedents listed below."

    return {
        "precedents": [p.__dict__ for p in precedents],
        "summary": summary,
    }
