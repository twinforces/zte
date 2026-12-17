"""Revoked PIV set: miss is No. TTL rebuilds. remember() does not wait."""

from __future__ import annotations

from revoked_cache import RevokedCache


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_miss_is_no() -> None:
    clock = Clock()
    src = {"stolen"}
    cache = RevokedCache(ttl=5, loader=lambda: src, clock=clock)
    assert cache.contains("stolen") is True
    assert cache.contains("gov") is False


def test_remember_skips_ttl() -> None:
    clock = Clock()
    src: set[str] = set()
    cache = RevokedCache(ttl=5, loader=lambda: src, clock=clock)
    assert cache.contains("k1") is False
    cache.remember("k1")
    assert cache.contains("k1") is True


def test_ttl_reloads_from_loader() -> None:
    clock = Clock()
    src: set[str] = set()
    cache = RevokedCache(ttl=5, loader=lambda: src, clock=clock)
    assert cache.contains("k1") is False
    src.add("k1")
    clock.t = 4.9
    assert cache.contains("k1") is False
    clock.t = 5.1
    assert cache.contains("k1") is True
