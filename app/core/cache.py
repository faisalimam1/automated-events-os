"""
cache.py
--------
In-process LRU cache for AI responses, keyed by a hash of (model + prompt).

Why in-process: hobby-grade. Resets on every Railway redeploy — that's
acceptable for content generation (worst case: one extra Groq call).

Why prompt-hash key: lets us cache without knowing the call shape ahead
of time, and is collision-resistant enough for our scale (~thousands of
prompts, not billions).

Configurable via .env:
  AI_CACHE_TTL_SECONDS=86400  (24h)
  AI_CACHE_MAX_ENTRIES=500
  AI_CACHE_DISABLED=1         (kill switch — bypasses cache entirely)
"""
import hashlib
import os
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Optional

from app.core.logging import get_logger

log = get_logger(__name__)

_TTL = int(os.getenv("AI_CACHE_TTL_SECONDS", "86400"))      # 24 hours
_MAX = int(os.getenv("AI_CACHE_MAX_ENTRIES", "500"))
_DISABLED = os.getenv("AI_CACHE_DISABLED", "").lower() in ("1", "true", "yes")


class _LRUCache:
    """Thread-safe LRU with per-entry TTL."""

    def __init__(self, max_entries: int, ttl_seconds: int):
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._max = max_entries
        self._ttl = ttl_seconds
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self.misses += 1
                return None
            expires_at, value = entry
            if expires_at < time.time():
                del self._store[key]
                self.misses += 1
                return None
            self._store.move_to_end(key)  # mark recently used
            self.hits += 1
            return value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = (time.time() + self._ttl, value)
            self._store.move_to_end(key)
            while len(self._store) > self._max:
                self._store.popitem(last=False)  # evict oldest

    def stats(self) -> dict:
        with self._lock:
            return {
                "size": len(self._store),
                "max": self._max,
                "ttl_seconds": self._ttl,
                "hits": self.hits,
                "misses": self.misses,
            }

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self.hits = self.misses = 0


_ai_cache = _LRUCache(max_entries=_MAX, ttl_seconds=_TTL)


def _make_key(namespace: str, *parts: str) -> str:
    h = hashlib.sha256()
    h.update(namespace.encode("utf-8"))
    h.update(b"\x00")
    for p in parts:
        h.update(p.encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()


def cached(namespace: str) -> Callable:
    """
    Decorator: cache a function's return value keyed by its string args.

    Usage:
        @cached("groq_content")
        def generate(prompt: str, model: str) -> dict: ...

    Skipped (decorator becomes pass-through) when AI_CACHE_DISABLED=1.
    """
    if _DISABLED:
        def passthrough(fn):
            return fn
        return passthrough

    def decorator(fn: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            key_parts = [repr(a) for a in args] + [f"{k}={v!r}" for k, v in sorted(kwargs.items())]
            key = _make_key(namespace, *key_parts)
            hit = _ai_cache.get(key)
            if hit is not None:
                log.info("ai_cache.hit", namespace=namespace)
                return hit
            result = fn(*args, **kwargs)
            _ai_cache.set(key, result)
            log.info("ai_cache.miss", namespace=namespace)
            return result
        wrapper.__wrapped__ = fn  # type: ignore[attr-defined]
        wrapper.__name__ = fn.__name__
        return wrapper

    return decorator


def get_or_set(namespace: str, key_parts: list[str], producer: Callable[[], Any]) -> Any:
    """Explicit form for places that need a custom key composition."""
    if _DISABLED:
        return producer()
    key = _make_key(namespace, *key_parts)
    hit = _ai_cache.get(key)
    if hit is not None:
        return hit
    value = producer()
    _ai_cache.set(key, value)
    return value


def stats() -> dict:
    return _ai_cache.stats()


def clear() -> None:
    _ai_cache.clear()
