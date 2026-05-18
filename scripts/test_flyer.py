"""
End-to-end test: generate content then produce a flyer.
Run from the project root:
    python scripts/test_flyer.py
"""

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.models.event import EventInput
from app.services.content_agent import generate_event_content
from app.services.flyer_service import generate_flyer


def get_input(prompt, default=None):
    if default:
        value = input(f"{prompt} [{default}]: ").strip()
        return value if value else default
    return input(f"{prompt}: ").strip()


print("=" * 50)
print("   Girl Geeks Event OS — Flyer Generator")
print("=" * 50)
print("Fill in your event details below.\n")

name           = get_input("Event name")
date           = get_input("Event date (e.g. 20 June 2025)")
theme          = get_input("Theme")
print("Event description — briefly describe what the event is, what participants will do, and why it matters.")
description    = get_input("Description")
audience       = get_input("Target audience", default="university students and women in tech")
location       = get_input("Location", default="Online via Zoom")
duration_hours = int(get_input("Duration in hours", default="3"))
prizes         = get_input("Prizes (press Enter to skip)", default="")
organizer      = get_input("Organizer name", default="Girl Geeks")

event = EventInput(
    name=name,
    date=date,
    theme=theme,
    description=description,
    audience=audience,
    location=location,
    duration_hours=duration_hours,
    prizes=prizes if prizes else None,
    organizer=organizer,
)

print("\n🚀 Step 1: Generating content with AI...")
content = generate_event_content(event)
print("✅ Content generated.\n")

print("🎨 Step 2: Generating flyer...")
html, saved_path = generate_flyer(event, content)
print(f"✅ Flyer saved to: {saved_path}")
print(f"\n👉 Open this file in your browser to see the flyer:\n   {saved_path}")
