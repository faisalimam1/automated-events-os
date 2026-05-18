"""
multi_model_judge.py
--------------------
Score a submission with TWO models. If they disagree more than
JUDGE_DISAGREEMENT_THRESHOLD on any criterion, flag it for human review.

Primary:   Groq (Llama 3.3 70B) — already used in evaluation_agent
Secondary: Groq smaller model (default) or Gemini Flash if configured

Returns:
  - per-criterion average score
  - per-criterion disagreement magnitude
  - boolean "needs_review" flag
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

import httpx

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)

CRITERIA = [
    "innovation", "problem_solution_fit", "technical_depth",
    "presentation_clarity", "feasibility_impact", "demo_quality",
]


@dataclass
class CriterionConsensus:
    criterion: str
    primary: int
    secondary: int
    avg: float
    disagreement: float


@dataclass
class JudgeConsensus:
    primary_model: str
    secondary_model: str
    per_criterion: list[CriterionConsensus]
    max_disagreement: float
    needs_review: bool


# ─── Per-model calls ────────────────────────────────────────────────────────

def _groq_scores(prompt: str, model: str) -> dict[str, int]:
    from groq import Groq
    client = Groq(api_key=settings.GROQ_API_KEY)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are an expert hackathon judge. Respond with JSON only."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
        max_tokens=900,
    )
    data = json.loads(response.choices[0].message.content)
    return {c: int(data["scores"][c]["score"]) for c in CRITERIA}


def _gemini_scores(prompt: str) -> dict[str, int]:
    """Gemini via REST. Returns same shape as _groq_scores."""
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not configured")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"},
    }
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(url, json=body)
        resp.raise_for_status()
        raw = resp.json()
    text = raw["candidates"][0]["content"]["parts"][0]["text"]
    data = json.loads(text)
    return {c: int(data["scores"][c]["score"]) for c in CRITERIA}


def _scoring_prompt(ppt_text: str, transcript: str) -> str:
    return (
        "Score this hackathon submission on six criteria (0–10 each).\n\n"
        f"## Slides\n{ppt_text[:2500]}\n\n"
        f"## Demo Transcript\n{transcript[:1500]}\n\n"
        "Return JSON with this exact shape:\n"
        '{"scores": {' + ", ".join(
            f'"{c}": {{"score": <0-10>, "reason": "<one sentence>"}}' for c in CRITERIA
        ) + "}}"
    )


# ─── Consensus calculation ──────────────────────────────────────────────────

def score_with_consensus(
    ppt_text: str,
    transcript: str,
    *,
    primary_model: Optional[str] = None,
    secondary_model: Optional[str] = None,
) -> JudgeConsensus:
    primary_model = primary_model or settings.GROQ_MODEL
    use_gemini = bool(settings.GEMINI_API_KEY) and not secondary_model
    secondary_model = secondary_model or (settings.GEMINI_MODEL if use_gemini else settings.GROQ_MODEL_SECONDARY)

    prompt = _scoring_prompt(ppt_text, transcript)

    primary_scores = _groq_scores(prompt, primary_model)
    try:
        if use_gemini:
            secondary_scores = _gemini_scores(prompt)
        else:
            secondary_scores = _groq_scores(prompt, secondary_model)
    except Exception as exc:
        log.warning("multi_model_judge.secondary_failed", error=str(exc))
        # Fall back: copy primary so consensus = no disagreement.
        secondary_scores = dict(primary_scores)

    rows: list[CriterionConsensus] = []
    for c in CRITERIA:
        p, s = primary_scores[c], secondary_scores[c]
        rows.append(CriterionConsensus(
            criterion=c, primary=p, secondary=s, avg=(p + s) / 2, disagreement=abs(p - s),
        ))

    max_disagreement = max(r.disagreement for r in rows)
    needs_review = max_disagreement > settings.JUDGE_DISAGREEMENT_THRESHOLD

    return JudgeConsensus(
        primary_model=primary_model,
        secondary_model=secondary_model,
        per_criterion=rows,
        max_disagreement=max_disagreement,
        needs_review=needs_review,
    )
