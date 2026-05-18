"""
hf_fallback.py
--------------
Hugging Face Inference API fallback for text generation. Used when Groq
is rate-limited, down, or returns a non-2xx status.

Why HF as fallback: free tier (~30k req/month), instruction-tuned models,
no payment method required.

Activation: set HF_API_KEY in .env. If absent, the fallback is a no-op
and the caller must handle the original Groq error.

Model choice: defaults to Mistral-7B-Instruct — small, fast, decent at JSON.
Override with HF_MODEL.
"""
import json
import os
from typing import Optional

import httpx

from app.core.logging import get_logger

log = get_logger(__name__)

HF_API_KEY = os.getenv("HF_API_KEY", "")
HF_MODEL = os.getenv("HF_MODEL", "mistralai/Mistral-7B-Instruct-v0.3")
_HF_URL = f"https://api-inference.huggingface.co/models/{HF_MODEL}"


def is_available() -> bool:
    return bool(HF_API_KEY)


def generate_json(prompt: str, *, max_new_tokens: int = 1500, temperature: float = 0.3) -> Optional[dict]:
    """
    Call HF Inference and parse the response as JSON.

    Returns the parsed dict on success, None on any failure (network,
    auth, JSON parse, missing key). Caller decides what to do with None.
    """
    if not HF_API_KEY:
        log.info("hf_fallback.skipped_no_key")
        return None

    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": max_new_tokens,
            "temperature": temperature,
            "return_full_text": False,
        },
        "options": {"wait_for_model": True},
    }

    try:
        with httpx.Client(timeout=60.0) as client:
            r = client.post(_HF_URL, headers=headers, json=payload)
            if r.status_code != 200:
                log.warning("hf_fallback.bad_status", status=r.status_code, body=r.text[:300])
                return None
            data = r.json()
    except Exception as exc:
        log.warning("hf_fallback.network_error", error=str(exc))
        return None

    # HF returns either a dict or list[dict] with "generated_text".
    text: Optional[str] = None
    if isinstance(data, list) and data and isinstance(data[0], dict):
        text = data[0].get("generated_text")
    elif isinstance(data, dict):
        text = data.get("generated_text")

    if not text:
        log.warning("hf_fallback.empty_response")
        return None

    # Extract the first JSON object from the text. HF doesn't enforce JSON mode.
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            return None
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        log.warning("hf_fallback.json_parse_failed", error=str(exc), preview=text[:200])
        return None
