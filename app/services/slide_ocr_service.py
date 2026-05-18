"""
slide_ocr_service.py
--------------------
OCR the embedded images/screenshots inside a .pptx. python-pptx returns
shape.text for text frames but ignores images — many decks put code,
diagrams, or architecture screenshots in images, hidden from text extraction.

Pipeline:
  1. Open the pptx as a zip
  2. Pull every media/* image
  3. Run pytesseract on each (resize big ones to keep it fast)
  4. Return concatenated text

Disabled by default. Enable with ENABLE_SLIDE_OCR=1 and `pip install pytesseract pillow`
plus a system-level Tesseract install on PATH.
"""
from __future__ import annotations

import io
import zipfile
from typing import List

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)

_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp")
_MAX_DIM = 1600  # px


def _ocr_image(data: bytes) -> str:
    try:
        from PIL import Image
        import pytesseract  # type: ignore
    except Exception as exc:
        log.warning("slide_ocr.deps_missing", error=str(exc))
        return ""
    try:
        img = Image.open(io.BytesIO(data))
        img.thumbnail((_MAX_DIM, _MAX_DIM))
        return pytesseract.image_to_string(img).strip()
    except Exception as exc:
        log.warning("slide_ocr.failed_one", error=str(exc))
        return ""


def ocr_pptx_images(pptx_path: str) -> str:
    """Return all OCR-recovered text from images inside the pptx. Empty if disabled."""
    if not settings.ENABLE_SLIDE_OCR:
        return ""
    chunks: List[str] = []
    try:
        with zipfile.ZipFile(pptx_path, "r") as zf:
            for name in zf.namelist():
                if not name.lower().startswith("ppt/media/"):
                    continue
                if not name.lower().endswith(_IMAGE_EXTS):
                    continue
                data = zf.read(name)
                text = _ocr_image(data)
                if text:
                    chunks.append(f"[OCR {name}]\n{text}")
    except zipfile.BadZipFile:
        log.warning("slide_ocr.not_a_zip", path=pptx_path)
        return ""
    if not chunks:
        return ""
    return "\n\n".join(chunks)
