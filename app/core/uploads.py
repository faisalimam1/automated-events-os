"""
uploads.py
----------
Defensive file validation — magic-byte checks, size caps, safe filenames.

Why magic bytes? Extensions lie. A `.pptx` is actually a ZIP, an `.mp4`
starts with `ftyp...` — if those signatures don't match what the user
claimed, we refuse the upload.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

_SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._-]+")

# Minimal magic-byte signatures. We only check the first ~12 bytes.
_PPTX_MAGIC = b"PK\x03\x04"  # zip / OOXML container
_VIDEO_MAGIC_TOKENS = (
    b"ftyp",        # MP4 / MOV — appears at offset 4
    b"\x1aE\xdf\xa3",  # Matroska / WebM EBML header
    b"RIFF",        # AVI / wav-like container
    b"OggS",        # Ogg
)


def safe_filename(name: str) -> str:
    """Strip path separators and anything sketchy. Keeps extension."""
    base = Path(name).name  # drop directory components
    cleaned = _SAFE_FILENAME.sub("_", base).strip("._") or "upload"
    return cleaned[:120]


def _peek(file: UploadFile, n: int = 16) -> bytes:
    pos = file.file.tell()
    head = file.file.read(n)
    file.file.seek(pos)
    return head


def _looks_like_pptx(head: bytes) -> bool:
    return head.startswith(_PPTX_MAGIC)


def _looks_like_video(head: bytes) -> bool:
    if any(tok in head for tok in _VIDEO_MAGIC_TOKENS):
        return True
    return False


def _check_size(file: UploadFile, max_bytes: int) -> int:
    """Return file size, raising if it's over the cap. Resets the cursor."""
    file.file.seek(0, 2)  # end
    size = file.file.tell()
    file.file.seek(0)
    if size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large: {size} bytes (max {max_bytes}).",
        )
    if size == 0:
        raise HTTPException(status_code=400, detail="Empty file upload.")
    return size


def _check_mime(file: UploadFile, allowed: Iterable[str]) -> None:
    allowed_set = {m.strip().lower() for m in allowed}
    if not allowed_set:
        return  # not configured → skip
    if file.content_type and file.content_type.lower() not in allowed_set:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported content type '{file.content_type}'. Allowed: {sorted(allowed_set)}",
        )


def validate_ppt(file: UploadFile) -> int:
    """Validate a PPTX upload. Returns the file size in bytes."""
    _check_mime(file, settings.ALLOWED_PPT_MIME)
    size = _check_size(file, settings.MAX_PPT_BYTES)
    head = _peek(file, 8)
    if not _looks_like_pptx(head):
        raise HTTPException(
            status_code=415,
            detail="File does not look like a valid .pptx (missing OOXML signature).",
        )
    return size


def validate_video(file: UploadFile) -> int:
    """Validate a video upload. Returns the file size in bytes."""
    _check_mime(file, settings.ALLOWED_VIDEO_MIME)
    size = _check_size(file, settings.MAX_VIDEO_BYTES)
    head = _peek(file, 16)
    if not _looks_like_video(head):
        raise HTTPException(
            status_code=415,
            detail="File does not look like a supported video format.",
        )
    return size
