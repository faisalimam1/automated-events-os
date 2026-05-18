"""
chat_notifier.py
----------------
Slack + Discord notifications via webhooks. Used to push live events
("New submission!", "5 minutes to deadline", "Plagiarism flagged"
events) into the community chat.

Webhooks only — no bot tokens needed for the basic flow. Add the bot-token
path later when we want slash commands.
"""
from __future__ import annotations

from typing import Optional

import httpx

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


def _post(url: str, payload: dict) -> bool:
    try:
        with httpx.Client(timeout=10.0) as client:
            r = client.post(url, json=payload)
            return r.status_code < 400
    except Exception as exc:
        log.warning("chat_notifier.failed", url=url, error=str(exc))
        return False


def post_slack(text: str, *, blocks: Optional[list] = None) -> bool:
    if not settings.SLACK_WEBHOOK_URL:
        return False
    payload: dict = {"text": text}
    if blocks:
        payload["blocks"] = blocks
    return _post(settings.SLACK_WEBHOOK_URL, payload)


def post_discord(content: str) -> bool:
    if not settings.DISCORD_WEBHOOK_URL:
        return False
    return _post(settings.DISCORD_WEBHOOK_URL, {"content": content[:1900]})


def broadcast(message: str) -> dict[str, bool]:
    """Post the same message to every configured destination."""
    return {
        "slack": post_slack(message),
        "discord": post_discord(message),
    }
