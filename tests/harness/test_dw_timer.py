"""Dropwizard UniformSnapshot p95 stays at max until 20 samples."""

from __future__ import annotations

from dw_timer import Meter, Timer, uniform_quantile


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
    assert empty.m1_rate == 0.0
    assert empty.m5_rate == 0.0
    assert empty.m15_rate == 0.0


def test_ewma_one_tick_is_events_over_five_seconds() -> None:
    m = Meter()
    m.mark(10)
    assert m.m1.rate == 0.0
    m.tick()
    assert m.m1.rate == 2.0
    assert m.m5.rate == 2.0
    assert m.m15.rate == 2.0
    t = Timer()
    for _ in range(10):
        t.update(1)
    t.tick()
    snap = t.snapshot()
    assert snap.m1_rate == 2.0
    assert snap.count == 10
