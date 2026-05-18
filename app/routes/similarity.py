"""
similarity.py (routes)
----------------------
API endpoints for plagiarism / similarity detection.

Endpoints:
  POST /api/v1/similarity/check/{event_name}
    → Run similarity check for all submissions in an event.
      Returns a summary with all pairwise scores and verdicts.
      Safe to call multiple times — re-running replaces old results.

  GET /api/v1/similarity/{event_name}
    → Retrieve stored similarity reports for an event.
      Returns flagged pairs first (sorted by combined_similarity desc).

  GET /api/v1/similarity/{event_name}/flagged
    → Only returns flagged and warning pairs. Useful for admin review.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.utils.database import get_session
from app.models.similarity import SimilarityReport, SimilarityReportResponse, SimilaritySummary
from app.services.similarity import run_similarity_check

router = APIRouter()


@router.post("/similarity/check/{event_name}", response_model=SimilaritySummary)
def check_similarity(event_name: str, session: Session = Depends(get_session)):
    """
    Run pairwise similarity detection for all extracted submissions in an event.

    This is a synchronous operation — it may take 10–30 seconds for large events
    as it runs local embeddings. For large events (50+ teams), consider making
    this a background task in a future iteration.
    """
    try:
        return run_similarity_check(event_name, session)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Similarity check failed: {str(e)}")


@router.get("/similarity/{event_name}", response_model=SimilaritySummary)
def get_similarity_reports(event_name: str, session: Session = Depends(get_session)):
    """
    Retrieve all stored similarity reports for an event.
    Reports are sorted by combined_similarity descending (worst first).
    """
    reports = session.exec(
        select(SimilarityReport).where(SimilarityReport.event_name == event_name)
    ).all()

    if not reports:
        raise HTTPException(
            status_code=404,
            detail=f"No similarity reports found for event '{event_name}'. "
                   f"Run POST /api/v1/similarity/check/{event_name} first."
        )

    sorted_reports = sorted(reports, key=lambda r: r.combined_similarity, reverse=True)

    flagged  = sum(1 for r in reports if r.verdict == "flagged")
    warnings = sum(1 for r in reports if r.verdict == "warning")
    clean    = sum(1 for r in reports if r.verdict == "clean")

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
            for r in sorted_reports
        ],
    )


@router.get("/similarity/{event_name}/flagged", response_model=list[SimilarityReportResponse])
def get_flagged_pairs(event_name: str, session: Session = Depends(get_session)):
    """
    Return only flagged and warning pairs for an event.
    Useful for quick admin review without scanning clean pairs.
    """
    reports = session.exec(
        select(SimilarityReport).where(
            SimilarityReport.event_name == event_name,
            SimilarityReport.verdict.in_(["flagged", "warning"]),
        )
    ).all()

    return sorted(
        [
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
            for r in reports
        ],
        key=lambda r: r.combined_similarity,
        reverse=True,
    )
