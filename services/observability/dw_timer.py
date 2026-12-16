"""Dropwizard Timer crib: decaying reservoir + UniformSnapshot percentiles.

metrics-core 4.2 ExponentiallyDecayingReservoir (Cormode forward decay,
size 1028, alpha 0.015) plus UniformSnapshot.getValue:

    pos = quantile * (n + 1)

That formula is why p95 stays at max until n >= 20. Not a bug. Weighted
snapshot on the decaying reservoir is the live sampler; percentile math
on the current values is the operational number.

Meter is Dropwizard's 1/5/15 EWMA (5s tick, UNIX-load-average alphas).
mean_rate is count / wall time. Pytest calls `Meter.tick()` instead of sleeping.
"""

from __future__ import annotations

import math
import random
import threading
import time
from dataclasses import dataclass
from typing import Any


DEFAULT_SIZE = 1028
DEFAULT_ALPHA = 0.015
RESCALE_SECONDS = 3600.0


def uniform_quantile(sorted_vals: list[int], quantile: float) -> float:
    """Codahale UniformSnapshot.getValue. q*(n+1); p95 is max while n < 20."""
    if quantile < 0.0 or quantile > 1.0 or math.isnan(quantile):
        raise ValueError(f"{quantile} is not in [0..1]")
    if not sorted_vals:
        return 0.0
    pos = quantile * (len(sorted_vals) + 1)
    index = int(pos)
    if index < 1:
        return float(sorted_vals[0])
    if index >= len(sorted_vals):
        return float(sorted_vals[-1])
    lower = float(sorted_vals[index - 1])
    upper = float(sorted_vals[index])
    return lower + (pos - math.floor(pos)) * (upper - lower)


class ExponentiallyDecayingReservoir:
    """Forward-decaying priority reservoir. Heavily biased to the last ~5 min."""

    def __init__(self, size: int = DEFAULT_SIZE, alpha: float = DEFAULT_ALPHA) -> None:
        self.size = size
        self.alpha = alpha
        self._values: dict[float, int] = {}
        self._count = 0
        self._start = time.time()
        self._last_scale = self._start
        self._lock = threading.Lock()

    def update(self, value: int) -> None:
        with self._lock:
            self._rescale_if_needed()
            now = time.time()
            weight = math.exp(self.alpha * (now - self._start))
            u = random.random()
            if u <= 0.0:
                u = 2.225e-308
            priority = weight / u
            self._count += 1
            if self._count <= self.size or not self._values:
                self._values[priority] = value
                return
            first = min(self._values)
            if first < priority:
                self._values.pop(first, None)
                self._values[priority] = value

    def values(self) -> list[int]:
        with self._lock:
            self._rescale_if_needed()
            return list(self._values.values())

    def _rescale_if_needed(self) -> None:
        now = time.time()
        if now - self._last_scale < RESCALE_SECONDS:
            return
        old_start = self._start
        self._start = now
        self._last_scale = now
        factor = math.exp(-self.alpha * (self._start - old_start))
        if factor == 0.0:
            self._values.clear()
            self._count = 0
            return
        scaled: dict[float, int] = {}
        for pri, val in self._values.items():
            scaled[pri * factor] = val
        self._values = scaled
        self._count = len(self._values)


# metrics-core EWMA: 1 - exp(-INTERVAL / 60 / minutes)
_INTERVAL = 5.0
_M1_ALPHA = 1.0 - math.exp(-_INTERVAL / 60.0 / 1.0)
_M5_ALPHA = 1.0 - math.exp(-_INTERVAL / 60.0 / 5.0)
_M15_ALPHA = 1.0 - math.exp(-_INTERVAL / 60.0 / 15.0)


class EWMA:
    """Codahale EWMA. Tick every 5s. Rate is events per second."""

    def __init__(self, alpha: float) -> None:
        self.alpha = alpha
        self.uncounted = 0
        self.rate = 0.0
        self.initialized = False

    def update(self, n: int) -> None:
        self.uncounted += n

    def tick(self) -> None:
        count = self.uncounted
        self.uncounted = 0
        instant = count / _INTERVAL
        if self.initialized:
            self.rate += self.alpha * (instant - self.rate)
        else:
            self.rate = instant
            self.initialized = True


class Meter:
    """Dropwizard Meter: count + 1/5/15 EWMA. No background thread."""

    def __init__(self, now: Any | None = None) -> None:
        self._now = now or time.monotonic
        self.count = 0
        self.start = self._now()
        self.last_tick = self.start
        self.m1 = EWMA(_M1_ALPHA)
        self.m5 = EWMA(_M5_ALPHA)
        self.m15 = EWMA(_M15_ALPHA)

    def mark(self, n: int = 1) -> None:
        self.tick_if_necessary()
        self.count += n
        self.m1.update(n)
        self.m5.update(n)
        self.m15.update(n)

    def tick(self) -> None:
        """One 5s EWMA step. Pytest. Not a daemon."""
        self.m1.tick()
        self.m5.tick()
        self.m15.tick()
        self.last_tick = self._now()

    def tick_if_necessary(self) -> None:
        age = self._now() - self.last_tick
        if age < _INTERVAL:
            return
        steps = int(age // _INTERVAL)
        self.last_tick += steps * _INTERVAL
        for _ in range(min(steps, 1000)):
            self.m1.tick()
            self.m5.tick()
            self.m15.tick()

    def mean_rate(self) -> float:
        if self.count == 0:
            return 0.0
        elapsed = max(self._now() - self.start, 1e-9)
        return self.count / elapsed


@dataclass(frozen=True)
class TimerSnapshot:
    count: int
    min: int
    max: int
    mean: float
    p95: float
    p99: float
    mean_rate: float
    m1_rate: float
    m5_rate: float
    m15_rate: float


class Timer:
    """Dropwizard Timer: histogram + Meter. Durations are nanoseconds."""

    def __init__(self) -> None:
        self.reservoir = ExponentiallyDecayingReservoir()
        self.meter = Meter()
        self._lock = threading.Lock()

    @property
    def count(self) -> int:
        return self.meter.count

    def update(self, duration_ns: int) -> None:
        with self._lock:
            self.meter.mark(1)
        self.reservoir.update(int(duration_ns))

    def tick(self) -> None:
        self.meter.tick()

    def snapshot(self) -> TimerSnapshot:
        self.meter.tick_if_necessary()
        vals = sorted(self.reservoir.values())
        n = self.meter.count
        rates = (
            self.meter.mean_rate(),
            self.meter.m1.rate,
            self.meter.m5.rate,
            self.meter.m15.rate,
        )
        if not vals:
            return TimerSnapshot(n, 0, 0, 0.0, 0.0, 0.0, *rates)
        total = float(sum(vals))
        return TimerSnapshot(
            count=n,
            min=vals[0],
            max=vals[-1],
            mean=total / len(vals),
            p95=uniform_quantile(vals, 0.95),
            p99=uniform_quantile(vals, 0.99),
            mean_rate=rates[0],
            m1_rate=rates[1],
            m5_rate=rates[2],
            m15_rate=rates[3],
        )
