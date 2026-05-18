"""
orchestrator.py
---------------
Central coordinator for the Girl Geeks Event OS pipeline.

Responsibilities:
  1. Define the canonical pipeline step sequence
  2. Run the pipeline for a submission (manually or for recovery)
  3. Report pipeline status for any submission or event
  4. Dispatch events to registered plugins at defined hook points

Pipeline steps (in order):
  intake → extract → evaluate → export → notify

Plugin system:
  Plugins implement OrchestratorPlugin and attach to lifecycle hooks.
  The orchestrator calls all registered plugins at each hook point.
  A plugin failure never crashes the pipeline — errors are logged only.

  Currently registered stubs (no-ops until implemented):
    - GoogleFormsPlugin  → intake hook  (poll Forms for new submissions)
    - GoogleSheetsPlugin → export hook  (write evaluation results to Sheets)

Adding a new integration:
  1. Subclass OrchestratorPlugin
  2. Override the hook method(s) you care about
  3. Call orchestrator.register_plugin(YourPlugin()) in main.py or lifespan

Public API:
  run_pipeline(submission_id)              → re-run pipeline from current state
  get_submission_status(submission_id)     → PipelineStatus snapshot
  get_event_status(event_name)             → list[PipelineStatus] for all submissions
"""

from __future__ import annotations

import traceback
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Protocol, runtime_checkable

from sqlmodel import Session, select

from app.models.submission import Submission
from app.models.evaluation import EvaluationResult
from app.models.similarity import SimilarityReport
from app.utils.database import engine


# ─── Pipeline Status ──────────────────────────────────────────────────────────

@dataclass
class PipelineStatus:
    """
    Full pipeline snapshot for one submission.
    Used by the admin dashboard to show progress per team.
    """
    submission_id: int
    team_name: str
    team_email: str
    event_name: str

    # Submission stage
    submission_status: str           # received | extracting | extracted | evaluated | extraction_failed | evaluation_failed
    submitted_at: datetime
    extracted_at: Optional[datetime]

    # Evaluation
    has_evaluation: bool
    final_score: Optional[float]
    evaluated_at: Optional[datetime]

    # Similarity
    similarity_verdict: Optional[str]   # clean | warning | flagged | None (not checked yet)

    # Derived
    @property
    def stage(self) -> str:
        """Human-readable current pipeline stage."""
        if self.submission_status == "received":
            return "Awaiting Extraction"
        if self.submission_status == "extracting":
            return "Extracting Content"
        if self.submission_status == "extraction_failed":
            return "Extraction Failed"
        if self.submission_status == "extracted" and not self.has_evaluation:
            return "Awaiting Evaluation"
        if self.submission_status == "evaluation_failed":
            return "Evaluation Failed"
        if self.has_evaluation and self.similarity_verdict is None:
            return "Awaiting Similarity Check"
        if self.similarity_verdict == "flagged":
            return "Flagged for Similarity"
        if self.similarity_verdict == "warning":
            return "Similarity Warning"
        if self.submission_status == "evaluated":
            return "Complete"
        return self.submission_status


# ─── Plugin Protocol ──────────────────────────────────────────────────────────

@runtime_checkable
class OrchestratorPlugin(Protocol):
    """
    Interface for orchestrator plugins.

    Override only the hooks you need. All hooks have no-op defaults.
    A plugin must never raise — log errors internally and return cleanly.

    Hook points:
      on_submission_received  → called after a submission is saved to DB
      on_extraction_complete  → called after PPT + video extraction finishes
      on_evaluation_complete  → called after AI evaluation is saved
      on_similarity_flagged   → called when a pair is flagged/warned
    """

    def on_submission_received(self, submission: Submission) -> None: ...
    def on_extraction_complete(self, submission: Submission) -> None: ...
    def on_evaluation_complete(self, submission: Submission, evaluation: EvaluationResult) -> None: ...
    def on_similarity_flagged(self, report: SimilarityReport) -> None: ...


# ─── Base Plugin ──────────────────────────────────────────────────────────────

class BasePlugin:
    """
    Concrete base class for plugins.
    Provides no-op implementations of all hooks.
    Subclass this — don't implement OrchestratorPlugin directly.
    """

    def on_submission_received(self, submission: Submission) -> None:
        pass

    def on_extraction_complete(self, submission: Submission) -> None:
        pass

    def on_evaluation_complete(self, submission: Submission, evaluation: EvaluationResult) -> None:
        pass

    def on_similarity_flagged(self, report: SimilarityReport) -> None:
        pass


# ─── Plugin Stubs ─────────────────────────────────────────────────────────────

class GoogleFormsPlugin(BasePlugin):
    """
    Pluggable integration with Google Forms.

    TODO (Phase 9 — Google Integration):
      - Poll Google Forms API for new responses
      - Map form fields to Submission model fields
      - Trigger submission intake via orchestrator
      - Requires: GOOGLE_FORMS_FORM_ID, GOOGLE_SERVICE_ACCOUNT_JSON in .env

    Currently: no-op. The intake step happens via the /submit API endpoint.
    """

    def on_submission_received(self, submission: Submission) -> None:
        # TODO: Optionally confirm receipt by updating a Google Sheet row
        pass


class GoogleSheetsPlugin(BasePlugin):
    """
    Pluggable integration with Google Sheets.

    TODO (Phase 9 — Google Integration):
      - Write evaluation results to a designated Google Sheet
      - Columns: Team, Score, Innovation, Technical Depth, Feedback, Flagged
      - Requires: GOOGLE_SHEETS_SHEET_ID, GOOGLE_SERVICE_ACCOUNT_JSON in .env

    Currently: no-op. Results are accessible via the evaluations API.
    """

    def on_evaluation_complete(self, submission: Submission, evaluation: EvaluationResult) -> None:
        # TODO: Append a row to the Google Sheet with evaluation results
        pass

    def on_similarity_flagged(self, report: SimilarityReport) -> None:
        # TODO: Highlight the flagged row in Google Sheets (red background)
        pass


# ─── Orchestrator ─────────────────────────────────────────────────────────────

class Orchestrator:
    """
    Central pipeline coordinator.

    Usage:
      orchestrator = Orchestrator()
      orchestrator.register_plugin(GoogleSheetsPlugin())
      orchestrator.dispatch_submission_received(submission)
    """

    def __init__(self):
        self._plugins: list[BasePlugin] = []

    def register_plugin(self, plugin: BasePlugin) -> None:
        self._plugins.append(plugin)
        print(f"[Orchestrator] Plugin registered: {type(plugin).__name__}")

    # ── Hook Dispatchers ──────────────────────────────────────────────────────

    def dispatch_submission_received(self, submission: Submission) -> None:
        self._call_all("on_submission_received", submission)

    def dispatch_extraction_complete(self, submission: Submission) -> None:
        self._call_all("on_extraction_complete", submission)

    def dispatch_evaluation_complete(self, submission: Submission, evaluation: EvaluationResult) -> None:
        self._call_all("on_evaluation_complete", submission, evaluation)

    def dispatch_similarity_flagged(self, report: SimilarityReport) -> None:
        self._call_all("on_similarity_flagged", report)

    def _call_all(self, hook: str, *args) -> None:
        """Call a hook on all registered plugins. Errors are logged, never raised."""
        for plugin in self._plugins:
            try:
                getattr(plugin, hook)(*args)
            except Exception:
                print(f"[Orchestrator] Plugin {type(plugin).__name__}.{hook} failed:")
                traceback.print_exc()

    # ── Pipeline Runner ───────────────────────────────────────────────────────

    def run_pipeline(self, submission_id: int) -> str:
        """
        Run or resume the pipeline for a submission from its current state.

        Useful for:
          - Manual recovery after a failure
          - Re-running evaluation after an update
          - Testing end-to-end without submitting a new file

        Returns a message describing what was triggered.
        """
        from app.services.extraction_service import run_extraction
        from app.services.evaluation_agent import evaluate_submission

        with Session(engine) as session:
            submission = session.get(Submission, submission_id)
            if not submission:
                return f"Submission {submission_id} not found."

            status = submission.status

        if status in ("received", "extraction_failed"):
            print(f"[Orchestrator] Running extraction for submission {submission_id}...")
            run_extraction(submission_id)   # extraction auto-chains to evaluation
            return "Extraction (and evaluation) triggered."

        if status in ("extracted", "evaluation_failed"):
            print(f"[Orchestrator] Running evaluation for submission {submission_id}...")
            evaluate_submission(submission_id)
            return "Evaluation triggered."

        if status == "evaluated":
            return "Submission is fully evaluated. Use /similarity/check/{event} to run similarity detection."

        return f"No action taken. Current status: {status}"

    # ── Status Queries ────────────────────────────────────────────────────────

    def get_submission_status(self, submission_id: int) -> Optional[PipelineStatus]:
        """Return full pipeline snapshot for a submission."""
        with Session(engine) as session:
            submission = session.get(Submission, submission_id)
            if not submission:
                return None

            evaluation = session.exec(
                select(EvaluationResult).where(
                    EvaluationResult.submission_id == submission_id
                )
            ).first()

            # Find worst similarity verdict for this submission
            reports_a = session.exec(
                select(SimilarityReport).where(
                    SimilarityReport.submission_id_a == submission_id
                )
            ).all()
            reports_b = session.exec(
                select(SimilarityReport).where(
                    SimilarityReport.submission_id_b == submission_id
                )
            ).all()

            all_verdicts = [r.verdict for r in reports_a + reports_b]
            similarity_verdict = None
            if "flagged" in all_verdicts:
                similarity_verdict = "flagged"
            elif "warning" in all_verdicts:
                similarity_verdict = "warning"
            elif all_verdicts:
                similarity_verdict = "clean"

        return PipelineStatus(
            submission_id=submission.id,
            team_name=submission.team_name,
            team_email=submission.team_email,
            event_name=submission.event_name,
            submission_status=submission.status,
            submitted_at=submission.submitted_at,
            extracted_at=submission.extracted_at,
            has_evaluation=evaluation is not None,
            final_score=evaluation.final_score if evaluation else None,
            evaluated_at=evaluation.evaluated_at if evaluation else None,
            similarity_verdict=similarity_verdict,
        )

    def get_event_status(self, event_name: str) -> list[PipelineStatus]:
        """Return pipeline snapshots for all submissions in an event."""
        with Session(engine) as session:
            submissions = session.exec(
                select(Submission).where(Submission.event_name == event_name)
            ).all()

        return [
            status for sub in submissions
            if (status := self.get_submission_status(sub.id)) is not None
        ]


# ─── Singleton ────────────────────────────────────────────────────────────────

# One orchestrator instance shared across the app.
# Plugins are registered once at startup in main.py lifespan.
orchestrator = Orchestrator()
orchestrator.register_plugin(GoogleFormsPlugin())
orchestrator.register_plugin(GoogleSheetsPlugin())
