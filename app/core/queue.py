"""
queue.py
--------
Background job queue. Falls back to in-process execution if REDIS_URL
is empty (good for local dev). Otherwise enqueues to arq.

Why arq? Async-native, single dependency (Redis), no broker zoo.

Usage:
    from app.core.queue import enqueue
    await enqueue("run_extraction", submission_id=42)

Worker entrypoint:
    python -m app.workers.runner
"""
from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable, Optional

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)

_TASK_REGISTRY: dict[str, Callable[..., Any]] = {}


def task(name: Optional[str] = None) -> Callable:
    """Decorator: register a function as a runnable task by name."""

    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        key = name or fn.__name__
        _TASK_REGISTRY[key] = fn
        fn.__task_name__ = key  # type: ignore[attr-defined]
        return fn

    return decorator


def all_tasks() -> dict[str, Callable[..., Any]]:
    return dict(_TASK_REGISTRY)


async def _run_inline(task_name: str, **kwargs: Any) -> Any:
    fn = _TASK_REGISTRY.get(task_name)
    if not fn:
        raise KeyError(f"Unknown task: {task_name}")
    log.info("queue.run_inline", task=task_name, kwargs=kwargs)
    if asyncio.iscoroutinefunction(fn):
        return await fn(**kwargs)
    return await asyncio.to_thread(fn, **kwargs)


async def enqueue(task_name: str, **kwargs: Any) -> str:
    """
    Schedule a task. Returns the job ID (or "inline:..." in dev).
    Safe to call from anywhere; never blocks the caller.
    """
    if not settings.REDIS_URL:
        # Dev path: fire-and-forget on the current loop.
        asyncio.create_task(_run_inline(task_name, **kwargs))
        return f"inline:{task_name}"

    try:
        from arq import create_pool
        from arq.connections import RedisSettings

        pool = await create_pool(RedisSettings.from_dsn(settings.REDIS_URL))
        try:
            job = await pool.enqueue_job(task_name, **kwargs, _queue_name=settings.QUEUE_NAME)
            log.info("queue.enqueued", task=task_name, job_id=getattr(job, "job_id", None))
            return getattr(job, "job_id", task_name)
        finally:
            await pool.close()
    except Exception as exc:  # pragma: no cover
        log.error("queue.enqueue_failed_falling_back_inline", error=str(exc), task=task_name)
        asyncio.create_task(_run_inline(task_name, **kwargs))
        return f"inline-fallback:{task_name}"


def enqueue_sync(task_name: str, **kwargs: Any) -> str:
    """Synchronous wrapper for places that aren't async (e.g. classic FastAPI sync routes)."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    if loop.is_running():
        # Inside a running loop — schedule and return immediately.
        asyncio.ensure_future(enqueue(task_name, **kwargs))
        return f"scheduled:{task_name}"
    return loop.run_until_complete(enqueue(task_name, **kwargs))
