"""
evaluation.py
-------------
DB model for AI evaluation results.

Design decisions:
- Each criterion has: ai_score, override_score (None = not overridden)
- final_score is computed: uses override if set, else ai_score
- Lists (strengths, improvements) stored as JSON strings in SQLite
- A judge can override individual criteria without re-running AI
"""

import json
from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field


class EvaluationResult(SQLModel, table=True):
    """Stores AI evaluation + optional judge overrides for a submission."""

    id: Optional[int] = Field(default=None, primary_key=True)
    submission_id: int = Field(index=True)

    # ── AI Scores (0–10 each) ─────────────────────────────────────────────
    ai_innovation: int
    ai_problem_solution_fit: int
    ai_technical_depth: int
    ai_presentation_clarity: int
    ai_feasibility_impact: int
    ai_demo_quality: int

    # ── AI Reasons ────────────────────────────────────────────────────────
    reason_innovation: str
    reason_problem_solution_fit: str
    reason_technical_depth: str
    reason_presentation_clarity: str
    reason_feasibility_impact: str
    reason_demo_quality: str

    # ── Judge Override Scores (None = not overridden) ─────────────────────
    override_innovation: Optional[int] = Field(default=None)
    override_problem_solution_fit: Optional[int] = Field(default=None)
    override_technical_depth: Optional[int] = Field(default=None)
    override_presentation_clarity: Optional[int] = Field(default=None)
    override_feasibility_impact: Optional[int] = Field(default=None)
    override_demo_quality: Optional[int] = Field(default=None)

    # ── Feedback (stored as JSON strings) ────────────────────────────────
    strengths: str = Field(default="[]")      # JSON list
    improvements: str = Field(default="[]")   # JSON list
    overall_feedback: str

    # ── Score Summary ─────────────────────────────────────────────────────
    ai_total: int           # raw AI sum (out of 60)
    rule_adjustment: float  # rule-based bonus/penalty
    final_score: float      # 0–100, recomputed after any override

    # ── Multi-model consensus (optional) ─────────────────────────────────
    consensus_json: Optional[str] = Field(default=None)   # full JudgeConsensus dump
    max_disagreement: Optional[float] = Field(default=None)
    needs_review: bool = Field(default=False)

    # ── Override Metadata ─────────────────────────────────────────────────
    overridden_by: Optional[str] = Field(default=None)
    overridden_at: Optional[datetime] = Field(default=None)

    # ── Timestamps ────────────────────────────────────────────────────────
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)


class EvaluationResponse(SQLModel):
    """API response — exposes computed final scores, not raw DB fields."""

    id: int
    submission_id: int

    # Per-criterion view: effective score (override if set, else ai) + reason
    innovation: int
    innovation_reason: str
    innovation_overridden: bool

    problem_solution_fit: int
    problem_solution_fit_reason: str
    problem_solution_fit_overridden: bool

    technical_depth: int
    technical_depth_reason: str
    technical_depth_overridden: bool

    presentation_clarity: int
    presentation_clarity_reason: str
    presentation_clarity_overridden: bool

    feasibility_impact: int
    feasibility_impact_reason: str
    feasibility_impact_overridden: bool

    demo_quality: int
    demo_quality_reason: str
    demo_quality_overridden: bool

    # Feedback
    strengths: list[str]
    improvements: list[str]
    overall_feedback: str

    # Scores
    ai_total: int
    rule_adjustment: float
    final_score: float

    # Override metadata
    overridden_by: Optional[str]
    overridden_at: Optional[datetime]
    evaluated_at: datetime

    @classmethod
    def from_db(cls, e: EvaluationResult) -> "EvaluationResponse":
        """Build API response from DB record, resolving overrides."""
        return cls(
            id=e.id,
            submission_id=e.submission_id,

            innovation=e.override_innovation if e.override_innovation is not None else e.ai_innovation,
            innovation_reason=e.reason_innovation,
            innovation_overridden=e.override_innovation is not None,

            problem_solution_fit=e.override_problem_solution_fit if e.override_problem_solution_fit is not None else e.ai_problem_solution_fit,
            problem_solution_fit_reason=e.reason_problem_solution_fit,
            problem_solution_fit_overridden=e.override_problem_solution_fit is not None,

            technical_depth=e.override_technical_depth if e.override_technical_depth is not None else e.ai_technical_depth,
            technical_depth_reason=e.reason_technical_depth,
            technical_depth_overridden=e.override_technical_depth is not None,

            presentation_clarity=e.override_presentation_clarity if e.override_presentation_clarity is not None else e.ai_presentation_clarity,
            presentation_clarity_reason=e.reason_presentation_clarity,
            presentation_clarity_overridden=e.override_presentation_clarity is not None,

            feasibility_impact=e.override_feasibility_impact if e.override_feasibility_impact is not None else e.ai_feasibility_impact,
            feasibility_impact_reason=e.reason_feasibility_impact,
            feasibility_impact_overridden=e.override_feasibility_impact is not None,

            demo_quality=e.override_demo_quality if e.override_demo_quality is not None else e.ai_demo_quality,
            demo_quality_reason=e.reason_demo_quality,
            demo_quality_overridden=e.override_demo_quality is not None,

            strengths=json.loads(e.strengths),
            improvements=json.loads(e.improvements),
            overall_feedback=e.overall_feedback,

            ai_total=e.ai_total,
            rule_adjustment=e.rule_adjustment,
            final_score=e.final_score,

            overridden_by=e.overridden_by,
            overridden_at=e.overridden_at,
            evaluated_at=e.evaluated_at,
        )


class ScoreOverrideRequest(SQLModel):
    """
    Payload for a judge to override one or more AI scores.
    Only include the fields you want to change — others stay as-is.
    Scores must be between 0 and 10.
    """
    override_innovation: Optional[int] = Field(default=None, ge=0, le=10)
    override_problem_solution_fit: Optional[int] = Field(default=None, ge=0, le=10)
    override_technical_depth: Optional[int] = Field(default=None, ge=0, le=10)
    override_presentation_clarity: Optional[int] = Field(default=None, ge=0, le=10)
    override_feasibility_impact: Optional[int] = Field(default=None, ge=0, le=10)
    override_demo_quality: Optional[int] = Field(default=None, ge=0, le=10)
    overridden_by: Optional[str] = Field(default="judge")
