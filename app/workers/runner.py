"""
runner.py
---------
arq worker entrypoint.

Run with:
    python -m app.workers.runner
    # or
    arq app.workers.runner.WorkerSettings

If REDIS_URL is unset, this file is still importable but the worker
won't have anything to consume — use inline execution instead.
"""
from __future__ import annotations

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.workers import tasks as _task_module  # noqa: F401 — registers tasks

configure_logging()
log = get_logger("worker")


def _arq_settings():
    from arq.connections import RedisSettings
    if not settings.REDIS_URL:
        raise RuntimeError("REDIS_URL is not configured — cannot start arq worker.")
    return RedisSettings.from_dsn(settings.REDIS_URL)


class WorkerSettings:  # consumed by arq
    from app.core.queue import all_tasks
    functions = list(all_tasks().values())
    queue_name = settings.QUEUE_NAME
    try:
        redis_settings = _arq_settings()
    except Exception as _exc:  # pragma: no cover
        log.warning("worker.redis_unavailable", error=str(_exc))
        redis_settings = None


if __name__ == "__main__":  # pragma: no cover
    from arq import run_worker
    run_worker(WorkerSettings)
