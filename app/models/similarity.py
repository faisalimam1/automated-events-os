"""
similarity.py (model)
---------------------
Stores pairwise similarity scores between two submissions in the same event.

One record = one pair (A, B). We never store (B, A) separately — pairs are
deduplicated by always keeping submission_id_a < submission_id_b.

Verdict logic:
  combined_similarity >= 0.85 → "flagged"
  combined_similarity >= 0.70 → "warning"
  combined_similarity <  0.70 → "clean"
"""

from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field


class SimilarityReport(SQLModel, table=True):
    """Pairwise similarity between two submissions in the same event."""

    id: Optional[int] = Field(default=None, primary_key=True)

    event_name: str = Field(index=True)

    # The two submissions being compared (always id_a < id_b — no duplicates)
    submission_id_a: int
    submission_id_b: int
    team_name_a: str
    team_name_b: str

    # Per-axis similarity scores (cosine similarity, 0.0 to 1.0)
    ppt_similarity: float
    transcript_similarity: float
    combined_similarity: float   # main signal used for verdict

    # Verdict based on combined_similarity
    verdict: str   # "clean" | "warning" | "flagged"

    checked_at: datetime = Field(default_factory=datetime.utcnow)


class SimilarityReportResponse(SQLModel):
    """API-facing response for a similarity report."""
    id: int
    event_name: str
    submission_id_a: int
    submission_id_b: int
    team_name_a: str
    team_name_b: str
    ppt_similarity: float
    transcript_similarity: float
    combined_similarity: float
    verdict: str
    checked_at: datetime


class SimilaritySummary(SQLModel):
    """Summary returned after running a similarity check for an event."""
    event_name: str
    total_pairs: int
    flagged: int
    warnings: int
    clean: int
    reports: list[SimilarityReportResponse]
