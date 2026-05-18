"""
rate_limit.py
-------------
slowapi-based rate limiter. Falls back to a no-op if slowapi isn't
installed so dev never breaks. Keyed by client IP for unauthenticated
endpoints, JWT sub for authenticated ones.

Usage:
    from app.core.rate_limit import limiter
    @router.post(...)
    @limiter.limit("5/minute")
    def submit(request: Request, ...): ...
"""
from __future__ import annotations

from typing import Callable

from fastapi import Request

from app.core.config import settings

try:
    from slowapi import Limiter
    from slowapi.errors import RateLimitExceeded
    from slowapi.util import get_remote_address
    _HAS_SLOWAPI = True
except Exception:  # pragma: no cover
    _HAS_SLOWAPI = False
    Limiter = None  # type: ignore[assignment]
    RateLimitExceeded = Exception  # type: ignore[assignment]
    get_remote_address = lambda req: getattr(req.client, "host", "anon")  # noqa: E731


def _user_or_ip_key(request: Request) -> str:
    user = getattr(request.state, "user", None)
    if user and getattr(user, "id", None):
        return f"user:{user.id}"
    return f"ip:{get_remote_address(request)}"


class _NoopLimiter:
    """Returned when slowapi is missing — decorators become pass-throughs."""

    def limit(self, _spec: str) -> Callable:
        def decorator(fn):
            return fn

        return decorator


if _HAS_SLOWAPI:
    limiter = Limiter(
        key_func=_user_or_ip_key,
        default_limits=[settings.RATE_LIMIT_DEFAULT],
        headers_enabled=True,
    )
else:
    limiter = _NoopLimiter()  # type: ignore[assignment]


def install(app) -> None:
    """Attach the limiter to a FastAPI app (idempotent, safe if missing)."""
    if not _HAS_SLOWAPI:
        return
    from slowapi.middleware import SlowAPIMiddleware

    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)

    @app.exception_handler(RateLimitExceeded)
    async def _rate_limit_handler(request: Request, exc: RateLimitExceeded):  # type: ignore[override]
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=429,
            content={"detail": f"Rate limit exceeded: {exc.detail}"},
        )
