"""
inclusive.py (route)
--------------------
Run the inclusive-language check against arbitrary text.

  POST /api/v1/inclusive-check
  body: {"text": "..."}
"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.inclusive_check import check

router = APIRouter(prefix="/api/v1", tags=["Inclusive Check"])


class TextIn(BaseModel):
    text: str


@router.post("/inclusive-check")
def run_inclusive_check(payload: TextIn):
    return check(payload.text)
