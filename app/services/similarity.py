"""
similarity.py (service)
-----------------------
Detects content similarity between team submissions in the same event.

How it works:
  1. Load all submissions for an event that have extracted content
  2. For every unique pair (A, B) — O(n²) but events have small n (< 100 teams)
  3. Embed PPT text, transcript, and combined text using sentence-transformers
  4. Compute cosine similarity for each axis
  5. Assign verdict based on combined_similarity threshold
  6. Save reports to DB (upsert — re-running replaces old results)

Embedding model: all-MiniLM-L6-v2
  - Lightweight (~80MB), runs locally, no API cost
  - Optimized for semantic similarity tasks
  - Downloaded once, cached by sentence-transformers automatically

Public API:
  run_similarity_check(event_name, session) → SimilaritySummary
"""

from itertools import combinations
from datetime import datetime

from sentence_transformers import SentenceTransformer, util
from sqlmodel import Session, select

from app.models.submission import Submission
from app.models.similarity import SimilarityReport, SimilarityReportResponse, SimilaritySummary

def _get_orchestrator():
    from app.services.orchestrator import orchestrator
    return orchestrator


def compute_similarity_for_event(event_name: str):
    """Background-task entrypoint: opens its own DB session."""
    from sqlmodel import Session as _S
    from app.utils.database import engine as _engine
    with _S(_engine) as session:
        return run_similarity_check(event_name, session)

# ─── Constants ────────────────────────────────────────────────────────────────

EMBED_MODEL = "all-MiniLM-L6-v2"

THRESHOLD_FLAGGED = 0.85
THRESHOLD_WARNING = 0.70


# ─── Verdict Helper ───────────────────────────────────────────────────────────

def _verdict(score: float) -> str:
    if score >= THRESHOLD_FLAGGED:
        return "flagged"
    if score >= THRESHOLD_WARNING:
        return "warning"
    return "clean"


# ─── Cosine Similarity Helper ─────────────────────────────────────────────────

def _cosine(model: SentenceTransformer, text_a: str, text_b: str) -> float:
    """Compute cosine similarity between two text strings. Returns 0.0–1.0."""
    if not text_a.strip() or not text_b.strip():
        return 0.0
    embeddings = model.encode([text_a, text_b], convert_to_tensor=True)
    score = float(util.cos_sim(embeddings[0], embeddings[1]))
    return round(max(0.0, min(1.0, score)), 4)


# ─── Core Service Function ────────────────────────────────────────────────────

def run_similarity_check(event_name: str, session: Session) -> SimilaritySummary:
    """
    Run pairwise similarity detection for all submissions in an event.

    Args:
        event_name: The event to check (matches Submission.event_name)
        session:    Active DB session

    Returns:
        SimilaritySummary — counts + full list of pairwise reports

    Raises:
        ValueError: if fewer than 2 extracted submissions are found
    """
    # Load all submissions with extracted content for this event
    submissions = session.exec(
        select(Submission).where(
            Submission.event_name == event_name,
            Submission.status.in_(["extracted", "evaluated"]),
        )
    ).all()

    if len(submissions) < 2:
        raise ValueError(
            f"Need at least 2 extracted submissions to run similarity check. "
            f"Found {len(submissions)} for event '{event_name}'."
        )

    print(f"[Similarity] Loading embedding model ({EMBED_MODEL})...")
    model = SentenceTransformer(EMBED_MODEL)

    # Pre-compute text for each submission (truncate to control compute time)
    def _combined(s: Submission) -> str:
        ppt = (s.ppt_text or "")[:2000]
        transcript = (s.video_transcript or "")[:1500]
        return f"{ppt} {transcript}".strip()

    print(f"[Similarity] Checking {len(submissions)} submissions → "
          f"{len(submissions) * (len(submissions) - 1) // 2} pairs...")

    reports = []

    for sub_a, sub_b in combinations(submissions, 2):
        # Always keep id_a < id_b to avoid duplicate pairs
        if sub_a.id > sub_b.id:
            sub_a, sub_b = sub_b, sub_a

        ppt_sim = _cosine(
            model,
            (sub_a.ppt_text or "")[:2000],
            (sub_b.ppt_text or "")[:2000],
        )
        transcript_sim = _cosine(
            model,
            (sub_a.video_transcript or "")[:1500],
            (sub_b.video_transcript or "")[:1500],
        )
        combined_sim = _cosine(model, _combined(sub_a), _combined(sub_b))

        verdict = _verdict(combined_sim)

        print(
            f"[Similarity] {sub_a.team_name} vs {sub_b.team_name}: "
            f"ppt={ppt_sim:.3f}, transcript={transcript_sim:.3f}, "
            f"combined={combined_sim:.3f} → {verdict.upper()}"
        )

        # Upsert: remove existing report for this pair before inserting fresh one
        existing = session.exec(
            select(SimilarityReport).where(
                SimilarityReport.submission_id_a == sub_a.id,
                SimilarityReport.submission_id_b == sub_b.id,
            )
        ).first()
        if existing:
            session.delete(existing)
            session.flush()

        report = SimilarityReport(
            event_name=event_name,
            submission_id_a=sub_a.id,
            submission_id_b=sub_b.id,
            team_name_a=sub_a.team_name,
            team_name_b=sub_b.team_name,
            ppt_similarity=ppt_sim,
            transcript_similarity=transcript_sim,
            combined_similarity=combined_sim,
            verdict=verdict,
            checked_at=datetime.utcnow(),
        )
        session.add(report)
        reports.append(report)

    session.commit()

    # Refresh to get auto-assigned IDs
    for r in reports:
        session.refresh(r)

    flagged = sum(1 for r in reports if r.verdict == "flagged")
    warnings = sum(1 for r in reports if r.verdict == "warning")
    clean = sum(1 for r in reports if r.verdict == "clean")

    print(
        f"[Similarity] Done. {flagged} flagged, {warnings} warnings, {clean} clean."
    )

    # Dispatch hook for flagged/warning pairs — plugins (e.g. GoogleSheetsPlugin) can act on these
    orch = _get_orchestrator()
    for r in reports:
        if r.verdict in ("flagged", "warning"):
            orch.dispatch_similarity_flagged(r)

    return SimilaritySummary(
        event_name=event_name,
        total_pairs=len(reports),
        flagged=flagged,
        warnings=warnings,
        clean=clean,
        reports=[
            SimilarityReportResponse(
                id=r.id,
                event_name=r.event_name,
                submission_id_a=r.submission_id_a,
                submission_id_b=r.submission_id_b,
                team_name_a=r.team_name_a,
                team_name_b=r.team_name_b,
                ppt_similarity=r.ppt_similarity,
                transcript_similarity=r.transcript_similarity,
                combined_similarity=r.combined_similarity,
                verdict=r.verdict,
                checked_at=r.checked_at,
            )
            for r in sorted(reports, key=lambda r: r.combined_similarity, reverse=True)
        ],
    )
