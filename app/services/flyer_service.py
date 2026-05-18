"""
flyer_service.py
----------------
Generates an HTML event flyer by injecting AI-generated content
into the flyer.html template.

Design:
- Reads the template from templates/flyer.html
- Replaces {{placeholders}} with real event data
- Saves the rendered HTML to data/flyers/<event_name>.html
- Also returns the HTML string so the API can serve it directly

No third-party templating engine needed — simple string replacement
keeps this dependency-free and easy to understand.
"""

import os
import re
from pathlib import Path

from app.models.content_models import EventInput, ContentOutput

# ─── Paths ────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent.parent.parent
TEMPLATE_PATH = BASE_DIR / "templates" / "flyer.html"
OUTPUT_DIR = BASE_DIR / "data" / "flyers"


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _safe_filename(name: str) -> str:
    """Convert event name to a safe filename, e.g. 'HackHer 2025' → 'hackher_2025.html'"""
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") + ".html"


def _render_agenda(agenda: list[str]) -> str:
    """Convert agenda list to HTML agenda items."""
    items = ""
    for item in agenda:
        items += f"""
        <div class="agenda-item">
          <div class="dot"></div>
          <span>{item}</span>
        </div>"""
    return items


def _render_hashtags(hashtags: list[str]) -> str:
    """Convert hashtag list to HTML badge spans."""
    return "".join(f'<span class="hashtag">{tag}</span>' for tag in hashtags)


# ─── Core Service Function ────────────────────────────────────────────────────

def generate_flyer(event: EventInput, content: ContentOutput) -> tuple[str, Path]:
    """
    Generate an HTML flyer for an event.

    Args:
        event:   EventInput — original event details (name, date, location, etc.)
        content: ContentOutput — AI-generated content (description, agenda, hashtags)

    Returns:
        tuple of:
          - html_string (str): the fully rendered HTML
          - output_path (Path): where the file was saved on disk
    """
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"Flyer template not found at: {TEMPLATE_PATH}")

    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    # Take only the first paragraph of the description for the flyer (keep it concise)
    short_description = content.event_description.split("\n")[0]

    replacements = {
        "{{event_name}}":       event.name,
        "{{organizer}}":        event.organizer or "Girl Geeks",
        "{{theme}}":            event.theme,
        "{{date}}":             event.date,
        "{{location}}":         event.location or "Online",
        "{{duration_hours}}":   str(event.duration_hours or 3),
        "{{event_description}}": short_description,
        "{{agenda_items}}":     _render_agenda(content.agenda),
        "{{hashtag_badges}}":   _render_hashtags(content.hashtags),
    }

    rendered = template
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)

    # Save to disk
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / _safe_filename(event.name)
    output_path.write_text(rendered, encoding="utf-8")

    return rendered, output_path
