"""
diarization_service.py
----------------------
Speaker diarization for demo videos — answers "who spoke, and for how long?".

Optional. Enabled only when ENABLE_DIARIZATION=1 and pyannote-audio is
importable. Falls back to a no-op (one-speaker assumption) otherwise.

Output schema:
  [{"speaker": "S0", "start": 0.0, "end": 12.3, "duration": 12.3}, ...]
plus an aggregate:
  {"S0": 47.2, "S1": 14.9, ...}  → seconds per speaker
"""
from __future__ import annotations

from typing import Any, Optional

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


def diarize(video_path: str) -> Optional[dict[str, Any]]:
    """Return per-speaker timing dict, or None if diarization is off/unavailable."""
    if not settings.ENABLE_DIARIZATION:
        return None
    try:
        from pyannote.audio import Pipeline  # type: ignore
    except Exception as exc:
        log.warning("diarization.unavailable", error=str(exc))
        return None

    try:
        pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1")
        diarization = pipeline(video_path)
        segments: list[dict] = []
        totals: dict[str, float] = {}
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            dur = float(turn.end - turn.start)
            segments.append({
                "speaker": speaker,
                "start": float(turn.start),
                "end": float(turn.end),
                "duration": dur,
            })
            totals[speaker] = totals.get(speaker, 0.0) + dur
        return {"segments": segments, "totals_seconds": totals}
    except Exception as exc:
        log.error("diarization.failed", error=str(exc))
        return None


def speaker_imbalance_warning(diarization: Optional[dict]) -> Optional[str]:
    """
    If one speaker dominated more than 80% of the demo, return a warning string
    that can be surfaced on the evaluation page.
    """
    if not diarization or not diarization.get("totals_seconds"):
        return None
    totals = diarization["totals_seconds"]
    total = sum(totals.values())
    if total <= 0:
        return None
    top_speaker, top_seconds = max(totals.items(), key=lambda kv: kv[1])
    share = top_seconds / total
    if share >= 0.8 and len(totals) > 1:
        return (
            f"One speaker ({top_speaker}) accounted for {share*100:.0f}% of the demo — "
            "consider whether contribution was balanced."
        )
    return None
