"""
audit.py
--------
Append-only audit log. Every privileged action (judge overrides,
similarity runs, admin status changes, content generation) writes one
row here.

NEVER mutate or delete rows. If you need to undo something, write a
compensating event.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Optional

from sqlmodel import Field, SQLModel


class AuditEvent(SQLModel, table=True):
    """One row per privileged action."""

    id: Optional[int] = Field(default=None, primary_key=True)
    actor_user_id: Optional[int] = Field(default=None, index=True)
    actor_email: Optional[str] = Field(default=None, index=True)
    action: str = Field(index=True)        # e.g. "evaluation.override"
    target_type: Optional[str] = Field(default=None, index=True)  # "submission"
    target_id: Optional[str] = Field(default=None, index=True)    # "42"
    request_id: Optional[str] = Field(default=None, index=True)
    payload_json: Optional[str] = Field(default=None)             # JSON-serialized
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


def serialize_payload(payload: Optional[dict[str, Any]]) -> Optional[str]:
    if payload is None:
        return None
    try:
        return json.dumps(payload, default=str)
    except (TypeError, ValueError):
        return json.dumps({"_unserializable": True})
