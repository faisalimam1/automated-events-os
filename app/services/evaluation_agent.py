"""
evaluation_agent.py
--------------------
AI-powered evaluation of team submissions using a mix of:

  1. Groq (Llama 3.3 70B) — rubric-based qualitative scoring
     Reads PPT text + video transcript, scores 6 criteria (0–10 each)
     with a reason for each score. JSON mode enforced.

  2. Rule-based signals — deterministic, instant
     - Slide count: penalizes very short or empty presentations
     - Transcript length: penalizes very short video demos
     These catch things the LLM might miss or inflate.

  3. Semantic consistency — sentence-transformers
     Measures cosine similarity between PPT text and video transcript.
     A low similarity score flags a mismatch (e.g., team read from notes
     unrelated to their slides). Applied as a small score adjustment.

Score flow:
  AI raw total (out of 60)
  → normalize to 100
  → apply rule_adjustment (±5 max)
  → apply semantic_adjustment (±3 max)
  → clamp to [0, 100]
  → final_score

Public API:
  evaluate_submission(submission_id) → EvaluationResult (saved to DB)
"""

import json
import os
from datetime import datetime
from pathlib import Path

from groq import Groq
from dotenv import load_dotenv
from sqlmodel import Session
from sentence_transformers import SentenceTransformer, util

from app.models.submission import Submission
from app.models.evaluation import EvaluationResult
from app.utils.database import engine
from app.services.notification_service import notify_admin

# Late import to avoid circular dependency (orchestrator imports evaluation_agent)
def _get_orchestrator():
    from app.services.orchestrator import orchestrator
    return orchestrator

load_dotenv()

# ─── Constants ────────────────────────────────────────────────────────────────

GROQ_MODEL = "llama-3.3-70b-versatile"
EMBED_MODEL = "all-MiniLM-L6-v2"   # lightweight, runs locally

# Rule-based thresholds
MIN_SLIDES = 5          # fewer than this → penalty
MAX_SLIDES = 25         # more than this → slight penalty (unfocused)
MIN_TRANSCRIPT_WORDS = 80   # fewer than this → demo quality penalty


# ─── Prompt Builder ───────────────────────────────────────────────────────────

def _build_eval_prompt(ppt_text: str, transcript: str) -> str:
    # Truncate to avoid token limits — keep most informative parts
    ppt_snippet = ppt_text[:3000] if len(ppt_text) > 3000 else ppt_text
    transcript_snippet = transcript[:2000] if len(transcript) > 2000 else transcript

    return f"""You are an expert judge evaluating a student hackathon submission for a women-in-tech event called Girl Geeks.

You have two inputs:
1. The text extracted from the team's PowerPoint slides
2. The transcript of their demo video

## PowerPoint Content
{ppt_snippet}

## Demo Video Transcript
{transcript_snippet}

## Evaluation Rubric
Score each criterion from 0 to 10. Be fair but critical. Justify every score with 1-2 sentences.

Criteria:
- innovation: Originality and creativity of the idea
- problem_solution_fit: Does the solution clearly address the stated problem?
- technical_depth: Quality of technical implementation, tools used, complexity
- presentation_clarity: Is the PPT well-structured, clear, and easy to follow?
- feasibility_impact: Is the solution realistic and does it have meaningful real-world impact?
- demo_quality: Confidence, clarity, and completeness of the video demo

## Output Format
Return a JSON object with exactly this structure:

{{
  "scores": {{
    "innovation":            {{"score": <0-10>, "reason": "<1-2 sentences>"}},
    "problem_solution_fit":  {{"score": <0-10>, "reason": "<1-2 sentences>"}},
    "technical_depth":       {{"score": <0-10>, "reason": "<1-2 sentences>"}},
    "presentation_clarity":  {{"score": <0-10>, "reason": "<1-2 sentences>"}},
    "feasibility_impact":    {{"score": <0-10>, "reason": "<1-2 sentences>"}},
    "demo_quality":          {{"score": <0-10>, "reason": "<1-2 sentences>"}}
  }},
  "strengths":        ["<strength 1>", "<strength 2>", "<strength 3>"],
  "improvements":     ["<area 1>", "<area 2>", "<area 3>"],
  "overall_feedback": "<2-3 sentence holistic summary>"
}}

Constraints:
- All scores must be integers between 0 and 10
- strengths: exactly 3 items
- improvements: exactly 3 items
- Do not add fields not listed above
"""


# ─── Rule-Based Adjuster ──────────────────────────────────────────────────────

def _compute_rule_adjustment(ppt_text: str, transcript: str) -> tuple[float, str]:
    """
    Compute a rule-based score adjustment based on objective signals.

    Returns:
        (adjustment, explanation) where adjustment is between -5 and +5
    """
    adjustment = 0.0
    notes = []

    # Slide count heuristic — count [Slide N] markers from extraction
    slide_count = ppt_text.count("[Slide ")
    if slide_count < MIN_SLIDES:
        adjustment -= 3.0
        notes.append(f"Only {slide_count} slide(s) detected (-3)")
    elif slide_count > MAX_SLIDES:
        adjustment -= 1.0
        notes.append(f"{slide_count} slides — presentation may be unfocused (-1)")

    # Transcript length heuristic
    word_count = len(transcript.split())
    if word_count < MIN_TRANSCRIPT_WORDS:
        adjustment -= 2.0
        notes.append(f"Very short demo transcript ({word_count} words) (-2)")
    elif word_count >= 300:
        adjustment += 1.0
        notes.append(f"Detailed demo transcript ({word_count} words) (+1)")

    explanation = "; ".join(notes) if notes else "No rule-based adjustments"
    return round(max(-5.0, min(5.0, adjustment)), 1), explanation


# ─── Semantic Consistency ─────────────────────────────────────────────────────

def _compute_semantic_adjustment(ppt_text: str, transcript: str) -> tuple[float, float]:
    """
    Measure how well the video transcript aligns with the slide content.

    A high similarity means the team actually talked about what's on their slides.
    A low similarity may indicate reading from unrelated notes or a weak connection.

    Returns:
        (adjustment, similarity_score) where:
          - adjustment is between -3 and +2
          - similarity_score is cosine similarity (0.0 to 1.0)
    """
    try:
        model = SentenceTransformer(EMBED_MODEL)

        ppt_snippet = ppt_text[:1500]
        transcript_snippet = transcript[:1000]

        embeddings = model.encode([ppt_snippet, transcript_snippet], convert_to_tensor=True)
        similarity = float(util.cos_sim(embeddings[0], embeddings[1]))

        if similarity >= 0.7:
            adjustment = 2.0
        elif similarity >= 0.5:
            adjustment = 1.0
        elif similarity >= 0.35:
            adjustment = 0.0
        elif similarity >= 0.2:
            adjustment = -1.5
        else:
            adjustment = -3.0

        return round(adjustment, 1), round(similarity, 3)

    except Exception as e:
        print(f"[Evaluation] Semantic similarity failed (skipping): {e}")
        return 0.0, 0.0


# ─── Core Evaluation Function ─────────────────────────────────────────────────

def evaluate_submission(submission_id: int) -> None:
    """
    Run the full evaluation pipeline for a submission.

    Called as a background task after extraction completes.
    Saves EvaluationResult to DB and notifies admin via email.

    Steps:
      1. Load submission from DB
      2. Call Groq for rubric scoring
      3. Apply rule-based adjustments
      4. Apply semantic consistency adjustment
      5. Compute final score
      6. Save to DB + update submission status
      7. Notify admin
    """
    with Session(engine) as session:
        submission = session.get(Submission, submission_id)
        if not submission:
            print(f"[Evaluation] Submission {submission_id} not found.")
            return

        ppt_text = submission.ppt_text or ""
        transcript = submission.video_transcript or ""

        if not ppt_text and not transcript:
            print(f"[Evaluation] No content to evaluate for submission {submission_id}.")
            return

        print(f"[Evaluation] Starting evaluation for submission {submission_id} ({submission.team_name})...")

        # ── Step 1: Groq AI Scoring ───────────────────────────────────────
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            print("[Evaluation] GROQ_API_KEY not set — aborting.")
            return

        client = Groq(api_key=api_key)

        try:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert hackathon judge. Always respond with valid JSON only.",
                    },
                    {
                        "role": "user",
                        "content": _build_eval_prompt(ppt_text, transcript),
                    },
                ],
                response_format={"type": "json_object"},
                temperature=0.3,   # lower = more consistent scoring
                max_tokens=1500,
            )

            data = json.loads(response.choices[0].message.content.strip())
            scores = data["scores"]

        except Exception as e:
            print(f"[Evaluation] Groq call failed for submission {submission_id}: {e}")
            submission.status = "evaluation_failed"
            session.add(submission)
            session.commit()
            return

        # ── Step 2: Extract AI scores ─────────────────────────────────────
        def _score(key): return int(scores[key]["score"])
        def _reason(key): return scores[key]["reason"]

        ai_innovation            = _score("innovation")
        ai_problem_solution_fit  = _score("problem_solution_fit")
        ai_technical_depth       = _score("technical_depth")
        ai_presentation_clarity  = _score("presentation_clarity")
        ai_feasibility_impact    = _score("feasibility_impact")
        ai_demo_quality          = _score("demo_quality")

        ai_total = (
            ai_innovation + ai_problem_solution_fit + ai_technical_depth
            + ai_presentation_clarity + ai_feasibility_impact + ai_demo_quality
        )

        # ── Step 3: Rule-based adjustment ────────────────────────────────
        rule_adjustment, rule_notes = _compute_rule_adjustment(ppt_text, transcript)
        print(f"[Evaluation] Rule adjustment: {rule_adjustment:+.1f} ({rule_notes})")

        # ── Step 4: Semantic consistency adjustment ───────────────────────
        semantic_adjustment, similarity = _compute_semantic_adjustment(ppt_text, transcript)
        print(f"[Evaluation] Semantic similarity: {similarity:.3f}, adjustment: {semantic_adjustment:+.1f}")

        # ── Step 5: Final score ───────────────────────────────────────────
        # Normalize AI total (out of 60) to 100, then apply adjustments
        normalized = (ai_total / 60) * 100
        total_adjustment = rule_adjustment + semantic_adjustment
        final_score = round(max(0.0, min(100.0, normalized + total_adjustment)), 1)

        # ── Step 6: Save to DB ────────────────────────────────────────────
        # ── Multi-model consensus (best-effort; non-blocking) ─────────────
        consensus_json = None
        max_disagreement = None
        needs_review = False
        try:
            from app.services.multi_model_judge import score_with_consensus
            consensus = score_with_consensus(ppt_text, transcript)
            consensus_json = json.dumps({
                "primary_model": consensus.primary_model,
                "secondary_model": consensus.secondary_model,
                "per_criterion": [c.__dict__ for c in consensus.per_criterion],
                "max_disagreement": consensus.max_disagreement,
                "needs_review": consensus.needs_review,
            })
            max_disagreement = consensus.max_disagreement
            needs_review = consensus.needs_review
        except Exception as _consensus_exc:
            print(f"[Evaluation] Consensus skipped: {_consensus_exc}")

        evaluation = EvaluationResult(
            submission_id=submission_id,
            consensus_json=consensus_json,
            max_disagreement=max_disagreement,
            needs_review=needs_review,

            ai_innovation=ai_innovation,
            ai_problem_solution_fit=ai_problem_solution_fit,
            ai_technical_depth=ai_technical_depth,
            ai_presentation_clarity=ai_presentation_clarity,
            ai_feasibility_impact=ai_feasibility_impact,
            ai_demo_quality=ai_demo_quality,

            reason_innovation=_reason("innovation"),
            reason_problem_solution_fit=_reason("problem_solution_fit"),
            reason_technical_depth=_reason("technical_depth"),
            reason_presentation_clarity=_reason("presentation_clarity"),
            reason_feasibility_impact=_reason("feasibility_impact"),
            reason_demo_quality=_reason("demo_quality"),

            strengths=json.dumps(data.get("strengths", [])),
            improvements=json.dumps(data.get("improvements", [])),
            overall_feedback=data.get("overall_feedback", ""),

            ai_total=ai_total,
            rule_adjustment=total_adjustment,
            final_score=final_score,

            evaluated_at=datetime.utcnow(),
        )

        session.add(evaluation)

        # Update submission status
        submission.status = "evaluated"
        session.add(submission)
        session.commit()

        print(f"[Evaluation] Done. Final score: {final_score}/100 for {submission.team_name}")

        # ── Step 7: Dispatch evaluation complete hook to plugins ──────────
        _get_orchestrator().dispatch_evaluation_complete(submission, evaluation)

        # ── Step 8: Notify admin ──────────────────────────────────────────
        notify_admin(
            subject=f"Evaluation Complete — {submission.team_name}",
            body=(
                f"Submission evaluated successfully.\n\n"
                f"Team:        {submission.team_name}\n"
                f"Email:       {submission.team_email}\n"
                f"Event:       {submission.event_name}\n"
                f"Final Score: {final_score}/100\n"
                f"AI Total:    {ai_total}/60\n"
                f"Adjustment:  {total_adjustment:+.1f} (rules + semantic)\n\n"
                f"Overall Feedback:\n{data.get('overall_feedback', '')}\n\n"
                f"View full evaluation at: /api/v1/evaluations/{evaluation.id}"
            ),
        )
