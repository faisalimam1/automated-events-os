"""Validate magic-byte + size checks reject obviously bad uploads."""
import io

import pytest
from fastapi import HTTPException
from starlette.datastructures import Headers, UploadFile

from app.core.uploads import safe_filename, validate_ppt, validate_video


def _make_upload(name: str, content: bytes, content_type: str) -> UploadFile:
    return UploadFile(
        filename=name,
        file=io.BytesIO(content),
        headers=Headers({"content-type": content_type}),
    )


def test_safe_filename_strips_path():
    assert safe_filename("../../etc/passwd") == "passwd"
    assert safe_filename("ok name.pptx") == "ok_name.pptx"


def test_ppt_rejects_non_zip_magic():
    bad = _make_upload(
        "fake.pptx",
        b"NOT-A-ZIP",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )
    with pytest.raises(HTTPException) as exc:
        validate_ppt(bad)
    assert exc.value.status_code == 415


def test_video_rejects_random_bytes():
    bad = _make_upload("fake.mp4", b"plain text here, not a video", "video/mp4")
    with pytest.raises(HTTPException) as exc:
        validate_video(bad)
    assert exc.value.status_code == 415


def test_video_accepts_mp4_header():
    good = _make_upload(
        "ok.mp4",
        b"\x00\x00\x00 ftypmp42\x00\x00\x00\x00mp42isomavc1",
        "video/mp4",
    )
    size = validate_video(good)
    assert size > 0
