"""Tests for the in-process LRU cache."""
from app.core import cache


def setup_function(_):
    cache.clear()


def test_cache_hit_miss():
    calls = []

    def producer():
        calls.append(1)
        return "value"

    cache.get_or_set("ns", ["k1"], producer)
    cache.get_or_set("ns", ["k1"], producer)
    cache.get_or_set("ns", ["k2"], producer)

    # First and third call exec the producer; the middle one is a cache hit.
    assert len(calls) == 2


def test_cache_stats_grow():
    cache.get_or_set("ns", ["a"], lambda: 1)
    cache.get_or_set("ns", ["b"], lambda: 2)
    stats = cache.stats()
    assert stats["size"] == 2
    assert stats["max"] >= 2
