"""Dropwizard UniformSnapshot p95 stays at max until 20 samples."""

from __future__ import annotations

from dw_timer import Timer, uniform_quantile


def test_p95_is_max_until_twenty_samples() -> None:
    vals = list(range(1, 20))
    assert uniform_quantile(vals, 0.95) == 19
    assert uniform_quantile(vals + [20], 0.95) == 19.95


def test_timer_p95_does_not_move_before_twenty() -> None:
    t = Timer()
    for ns in range(1, 20):
        t.update(ns)
    snap = t.snapshot()
    assert snap.count == 19
    assert snap.p95 == snap.max == 19
    t.update(20)
    later = t.snapshot()
    assert later.count == 20
    assert later.p95 == 19.95
    assert later.p95 != later.max


def test_empty_timer_quantile_is_zero() -> None:
    assert uniform_quantile([], 0.95) == 0.0
    empty = Timer().snapshot()
    assert empty.count == 0
    assert empty.p95 == 0.0
