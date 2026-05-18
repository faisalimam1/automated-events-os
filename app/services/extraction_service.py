"""
extraction_service.py
---------------------
Extracts content from submitted files:

1. extract_ppt_text()
   - Opens the .pptx file using python-pptx
   - Iterates over every slide and every text shape
   - Returns all slide text joined as a single string

2. transcribe_video()
   - Loads Whisper (tiny model — fast, good enough for demos)
   - Transcribes the video file locally (no API, no cost)
   - Returns the full transcript as a string

3. run_extraction()
   - Orchestrates both steps
   - Updates the Submission record in the DB throughout
   - Called as a FastAPI BackgroundTask so the server never blocks

Status flow:
  received → extracting → extracted
                        → extraction_failed (on error)
"""

import whisper
from pptx import Presentation
from datetime import datetime
from pathlib import Path
from sqlmodel import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.submission import Submission
from app.utils.database import engine
from app.services.diarization_service import diarize, speaker_imbalance_warning
from app.services.evaluation_agent import evaluate_submission
from app.services.slide_ocr_service import ocr_pptx_images

log = get_logger(__name__)


# ─── PPT Extraction ───────────────────────────────────────────────────────────

def extract_ppt_text(ppt_path: str) -> str:
    """
    Extract all text from a PowerPoint file.

    Iterates over every slide → every shape → every text frame.
    Returns a clean string with slide-by-slide text.
    """
    path = Path(ppt_path)
    if not path.exists():
        raise FileNotFoundError(f"PPT file not found: {ppt_path}")

    prs = Presentation(ppt_path)
    slides_text = []

    for slide_num, slide in enumerate(prs.slides, start=1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    line = para.text.strip()
                    if line:
                        texts.append(line)

        if texts:
            slides_text.append(f"[Slide {slide_num}]\n" + "\n".join(texts))

    combined = "\n\n".join(slides_text) if slides_text else ""
    # Optional: OCR images inside the deck (feature-flagged)
    ocr_text = ocr_pptx_images(ppt_path)
    if ocr_text:
        combined = (combined + "\n\n" + ocr_text).strip()
    return combined or "No text found in presentation."


# ─── Video Transcription ──────────────────────────────────────────────────────

def transcribe_video(video_path: str) -> str:
    """
    Transcribe a video file using OpenAI Whisper (runs locally).

    Uses the 'tiny' model — fast and lightweight.
    For better accuracy on longer videos, switch to 'base' or 'small'.

    Returns the full transcript as a plain string.
    """
    path = Path(video_path)
    if not path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    # Load model — downloads once, cached locally after first use
    model = whisper.load_model(settings.WHISPER_MODEL)
    result = model.transcribe(video_path)
    return result["text"].strip()


# ─── Orchestrator ─────────────────────────────────────────────────────────────

def run_extraction(submission_id: int):
    """
    Run the full extraction pipeline for a submission.

    This function is called as a FastAPI BackgroundTask — it runs
    after the HTTP response is already sent, so the user never waits.

    Steps:
      1. Load submission from DB
      2. Mark status as 'extracting'
      3. Extract PPT text
      4. Transcribe video
      5. Save results + mark status as 'extracted'
      6. On any error: mark status as 'extraction_failed'
    """
    # Each background task needs its own DB session
    with Session(engine) as session:
        submission = session.get(Submission, submission_id)
        if not submission:
            print(f"[Extraction] Submission {submission_id} not found.")
            return

        # Mark as in-progress
        submission.status = "extracting"
        session.add(submission)
        session.commit()

        try:
            print(f"[Extraction] Starting PPT extraction for submission {submission_id}...")
            ppt_text = extract_ppt_text(submission.ppt_path)

            print(f"[Extraction] Starting video transcription for submission {submission_id}...")
            transcript = transcribe_video(submission.video_path)

            # Save results
            submission.ppt_text = ppt_text
            submission.video_transcript = transcript

            # Optional: diarization
            diarization = diarize(submission.video_path) if settings.ENABLE_DIARIZATION else None
            if diarization is not None:
                import json as _json
                submission.diarization_json = _json.dumps(diarization)
                warning = speaker_imbalance_warning(diarization)
                if warning:
                    log.info("extraction.diarization_warning", submission_id=submission_id, warning=warning)

            submission.status = "extracted"
            submission.extracted_at = datetime.utcnow()

            session.add(submission)
            session.commit()
            print(f"[Extraction] ✅ Extraction complete for submission {submission_id}.")

            # Index this submission so cross-event search picks it up.
            try:
                from app.services.embeddings_index import index_submission
                index_submission(submission_id)
            except Exception as _idx_exc:
                log.warning("extraction.indexing_skipped", error=str(_idx_exc))

            # Auto-trigger evaluation now that content is ready
            print(f"[Extraction] Triggering evaluation for submission {submission_id}...")
            evaluate_submission(submission_id)

        except Exception as e:
            submission.status = "extraction_failed"
            print(f"[Extraction] ❌ Extraction failed for submission {submission_id}: {e}")
            session.add(submission)
            session.commit()
