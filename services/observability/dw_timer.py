"""Dropwizard Timer crib: decaying reservoir + UniformSnapshot percentiles.

metrics-core 4.2 ExponentiallyDecayingReservoir (Cormode forward decay,
size 1028, alpha 0.015) plus UniformSnapshot.getValue:

    pos = quantile * (n + 1)

That formula is why p95 stays at max until n >= 20. Not a bug. Weighted
snapshot on the decaying reservoir is the live sampler; percentile math
on the current values is the operational number.

Meter count is the rate side of Timer. EWMA 1/5/15 wait on a 5s tick;
mean_rate is count / wall time so pytest does not sleep.
"""

from __future__ import annotations

import math
import random
import threading
import time
from dataclasses import dataclass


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


@dataclass(frozen=True)
class TimerSnapshot:
    count: int
    min: int
    max: int
    mean: float
    p95: float
    p99: float
    mean_rate: float


class Timer:
    """Dropwizard Timer: histogram + count. Durations are nanoseconds."""

    def __init__(self) -> None:
        self.reservoir = ExponentiallyDecayingReservoir()
        self.count = 0
        self._started = time.monotonic()
        self._lock = threading.Lock()

    def update(self, duration_ns: int) -> None:
        with self._lock:
            self.count += 1
        self.reservoir.update(int(duration_ns))

    def snapshot(self) -> TimerSnapshot:
        vals = sorted(self.reservoir.values())
        elapsed = max(time.monotonic() - self._started, 1e-9)
        n = self.count
        if not vals:
            return TimerSnapshot(n, 0, 0, 0.0, 0.0, 0.0, n / elapsed)
        total = float(sum(vals))
        return TimerSnapshot(
            count=n,
            min=vals[0],
            max=vals[-1],
            mean=total / len(vals),
            p95=uniform_quantile(vals, 0.95),
            p99=uniform_quantile(vals, 0.99),
            mean_rate=n / elapsed,
        )
