"""
Interactive test script for content_agent.py
Run from the project root:
    python scripts/test_content_agent.py
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.models.event import EventInput
from app.services.content_agent import generate_event_content


def get_input(prompt, default=None):
    """Helper to get input with an optional default value."""
    if default:
        value = input(f"{prompt} [{default}]: ").strip()
        return value if value else default
    return input(f"{prompt}: ").strip()


print("=" * 50)
print("   Girl Geeks Event OS — Content Generator")
print("=" * 50)
print("Fill in your event details below.")
print("Press Enter to use the default value shown in [brackets].\n")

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

print("\n🚀 Generating content...\n")

result = generate_event_content(event)

print("✅ SUCCESS — Structured Output:\n")
print(f"📝 Event Description:\n{result.event_description}\n")
print(f"📧 Email Announcement:\n{result.email_announcement}\n")
print(f"📱 Social Media Post:\n{result.social_media_post}\n")
print("🗓️  Agenda:")
for item in result.agenda:
    print(f"   - {item}")
print(f"\n#️⃣  Hashtags: {' '.join(result.hashtags)}")
