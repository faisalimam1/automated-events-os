from pydantic import BaseModel, Field
from typing import List, Optional


class EventInput(BaseModel):
    """Input model for event content generation."""
    name: str = Field(..., description="Name of the event")
    date: str = Field(..., description="Event date, e.g. '15 May 2025'")
    theme: str = Field(..., description="Theme or topic of the event")
    description: str = Field(..., description="A brief description of the event — what it is, what participants will do, and why it matters")
    audience: str = Field(..., description="Target audience, e.g. 'university students'")
    location: Optional[str] = Field(default="Online", description="Venue or 'Online'")
    duration_hours: Optional[int] = Field(default=3, description="Duration in hours")
    prizes: Optional[str] = Field(default=None, description="Prize details if any")
    organizer: Optional[str] = Field(default="Girl Geeks", description="Organizer name")


class ContentOutput(BaseModel):
    """Structured AI-generated content for an event."""
    event_description: str = Field(..., description="Full event description (2-3 paragraphs)")
    email_announcement: str = Field(..., description="Email body to send to participants")
    social_media_post: str = Field(..., description="Short post for Instagram/LinkedIn")
    agenda: List[str] = Field(..., description="Ordered list of agenda items with times")
    hashtags: List[str] = Field(..., description="Relevant hashtags for promotion")
