"""
logging.py
----------
Structured logging with structlog.

Every log line is JSON in production, including the request_id so you can
grep one team's pipeline end-to-end. Falls back to console formatting in
dev for readability.

Usage:
    from app.core.logging import get_logger
    log = get_logger(__name__)
    log.info("submission.received", submission_id=42, team="Bytecode")
"""
from __future__ import annotations

import logging
import sys
from typing import Any

from app.core.config import settings

try:
    import structlog
    _HAS_STRUCTLOG = True
except Exception:  # pragma: no cover — structlog optional in dev
    _HAS_STRUCTLOG = False


def _stdlib_setup() -> None:
    logging.basicConfig(
        level=settings.LOG_LEVEL,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
        force=True,
    )


def configure_logging() -> None:
    _stdlib_setup()
    if not _HAS_STRUCTLOG:
        return

    processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    if settings.LOG_FORMAT == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, settings.LOG_LEVEL, logging.INFO)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None):
    if _HAS_STRUCTLOG:
        return structlog.get_logger(name)
    return logging.getLogger(name or "app")


def bind_request_context(**kwargs: Any) -> None:
    """Attach key-value pairs to every log line emitted in this request."""
    if _HAS_STRUCTLOG:
        structlog.contextvars.bind_contextvars(**kwargs)


def clear_request_context() -> None:
    if _HAS_STRUCTLOG:
        structlog.contextvars.clear_contextvars()
