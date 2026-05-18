"""
observability.py
----------------
Sentry initialization. No-op when SENTRY_DSN is unset.

Why gated: hobby projects shouldn't pay for an SDK they don't use, and
the SDK should never become a deploy blocker if the install fails.
"""
import os
from typing import Optional

from app.core.logging import get_logger

log = get_logger(__name__)


def init_sentry(*, environment: Optional[str] = None) -> bool:
    """
    Wire Sentry if SENTRY_DSN is set and the SDK is importable.
    Returns True if Sentry was actually initialized.

    Env:
      SENTRY_DSN
      SENTRY_TRACES_SAMPLE_RATE  (default 0.0 — performance off by default)
      SENTRY_ENVIRONMENT         (defaults to ENV)
    """
    dsn = os.getenv("SENTRY_DSN", "").strip()
    if not dsn:
        return False

    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration
    except ImportError:
        log.warning("sentry.sdk_missing", hint="pip install 'sentry-sdk[fastapi]'")
        return False

    try:
        sentry_sdk.init(
            dsn=dsn,
            environment=environment or os.getenv("SENTRY_ENVIRONMENT", os.getenv("ENV", "development")),
            traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.0")),
            send_default_pii=False,
            integrations=[FastApiIntegration(), StarletteIntegration()],
        )
        log.info("sentry.initialized")
        return True
    except Exception as exc:  # pragma: no cover
        log.warning("sentry.init_failed", error=str(exc))
        return False
