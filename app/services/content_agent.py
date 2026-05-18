"""
content_agent.py
----------------
Responsible for AI-powered event content generation.

Design:
- Takes EventInput (structured data)
- Builds a prompt and sends it to Groq (Llama 3.3 70B)
- Uses Groq's JSON mode (response_format={"type": "json_object"})
  so the model is forced to return valid JSON at the infrastructure level
- Validates the response against ContentOutput Pydantic schema
- Raises clear errors if the output is malformed

This service is framework-agnostic — it can be called from a route,
a script, a test, or a CLI without needing FastAPI running.
"""

import json
import os
from groq import Groq
from dotenv import load_dotenv

from app.core.cache import get_or_set
from app.models.content_models import EventInput, ContentOutput

load_dotenv()

# ─── Constants ────────────────────────────────────────────────────────────────

MODEL = "llama-3.3-70b-versatile"

# ─── Prompt Builder ───────────────────────────────────────────────────────────

def _build_prompt(event: EventInput) -> str:
    prizes_line = f"- Prizes: {event.prizes}" if event.prizes else ""

    return f"""You are an expert event coordinator and copywriter for a women-in-tech community called Girl Geeks.

Given the following event details, generate all required marketing and logistics content.

## Event Details
- Name: {event.name}
- Date: {event.date}
- Theme: {event.theme}
- Audience: {event.audience}
- Location: {event.location}
- Duration: {event.duration_hours} hours
- Organizer: {event.organizer}
{prizes_line}

## Event Description (provided by organizer — use this as the core context)
{event.description}

## Output Requirements
Return a JSON object with exactly these fields:

{{
  "event_description": "<warm, inspiring 2-3 paragraph event description>",
  "email_announcement": "<professional email body with date, location, and call-to-action>",
  "social_media_post": "<engaging post for Instagram or LinkedIn, max 280 characters>",
  "agenda": ["<time - activity>", "..."],
  "hashtags": ["#Tag1", "#Tag2", "..."]
}}

## Constraints
- event_description: warm, inspiring, 2-3 paragraphs
- email_announcement: professional tone, include date/location/CTA
- social_media_post: max 280 characters
- agenda: realistic for a {event.duration_hours}-hour event, at least 4 items with times
- hashtags: 5 to 8 relevant hashtags
"""


# ─── Core Service Function ────────────────────────────────────────────────────

def generate_event_content(event: EventInput) -> ContentOutput:
    """
    Generate structured marketing content for a Girl Geeks event using Groq.

    Args:
        event: EventInput — structured event details

    Returns:
        ContentOutput — validated, structured AI-generated content

    Raises:
        EnvironmentError: if GROQ_API_KEY is missing
        ValueError: if Groq returns malformed or incomplete JSON
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is not set in .env file.")

    client = Groq(api_key=api_key)
    prompt = _build_prompt(event)

    def _call_groq() -> str:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert event coordinator. Always respond with valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},  # JSON mode — enforced at model level
            temperature=0.7,
            max_tokens=2048,
        )
        return response.choices[0].message.content.strip()

    try:
        raw_response = get_or_set("groq_content", [MODEL, prompt], _call_groq)
    except Exception as groq_exc:
        # Try the HF fallback once before surfacing the error.
        from app.services.hf_fallback import generate_json, is_available
        if not is_available():
            raise
        fallback_data = generate_json(prompt, temperature=0.7)
        if not fallback_data:
            raise
        raw_response = json.dumps(fallback_data)
        # Note: we intentionally don't cache the fallback result — if Groq
        # comes back online, we want the next call to use the better model.

    # Parse JSON — should always succeed with JSON mode, but we guard anyway
    try:
        data = json.loads(raw_response)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Groq returned non-JSON output.\n\nRaw response:\n{raw_response}\n\nError: {e}"
        )

    # Validate all required fields are present and correctly typed
    try:
        content = ContentOutput(**data)
    except Exception as e:
        raise ValueError(f"Groq output did not match ContentOutput schema: {e}")

    # Inclusive-content check (logs flags, doesn't block).
    try:
        from app.core.logging import get_logger
        from app.services.inclusive_check import check
        log = get_logger(__name__)
        for field in ("event_description", "email_announcement", "social_media_post"):
            value = getattr(content, field, "") or ""
            result = check(value)
            if not result["ok"]:
                log.warning("content.inclusive_flag", field=field, issues=result["issues"])
    except Exception:
        pass  # never block content generation on the check

    return content
