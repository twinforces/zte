"""Timer p95 interpolates. Rates stay Dropwizard 1/5/15 EWMA."""

from __future__ import annotations

import pytest

from dw_timer import Histogram, Meter, Timer, error_rate, interpolated_quantile


def test_p95_moves_before_twenty_samples() -> None:
    vals = list(range(1, 20))
    p95 = interpolated_quantile(vals, 0.95)
    assert p95 == pytest.approx(18.1)
    assert p95 < 19
    assert interpolated_quantile(vals + [20], 0.95) == pytest.approx(19.05)


def test_timer_p95_is_not_max_on_nineteen() -> None:
    t = Timer()
    for ns in range(1, 20):
        t.update(ns)
    snap = t.snapshot()
    assert snap.count == 19
    assert snap.max == 19
    assert snap.p95 == pytest.approx(18.1)
    assert snap.p95 < snap.max


def test_empty_timer_quantile_is_zero() -> None:
    assert interpolated_quantile([], 0.95) == 0.0
    empty = Timer().snapshot()
    assert empty.count == 0
    assert empty.p95 == 0.0
    assert empty.m1_rate == 0.0
    assert empty.m5_rate == 0.0
    assert empty.m15_rate == 0.0


def test_error_rate_is_ratio_not_absolute() -> None:
    assert error_rate(1, 10) == pytest.approx(0.1)
    assert error_rate(10, 10) == pytest.approx(1.0)
    assert error_rate(0, 100) == 0.0
    assert error_rate(5, 0) == 0.0


def test_histogram_has_percentiles_not_rates() -> None:
    h = Histogram()
    for ns in range(1, 20):
        h.update(ns)
    snap = h.snapshot()
    assert snap.p95 == pytest.approx(18.1)
    assert snap.p95 < snap.max
    assert not hasattr(snap, "m1_rate")
    assert not hasattr(snap, "mean_rate")


def test_timer_is_histogram_plus_meter() -> None:
    t = Timer()
    t.histogram.update(1)
    t.meter.mark(1)
    t.meter.tick()
    snap = t.snapshot()
    assert snap.count == 1
    assert snap.p95 == 1
    assert snap.m1_rate == pytest.approx(0.2)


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
