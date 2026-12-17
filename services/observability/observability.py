"""ObservabilityDriver: metrics and traces. Default sink is nowhere.

OpenTelemetry Protocol (OTLP) is the live export. Grafana (native or Compose)
reads Tempo. Tests inject MemoryObservabilityDriver. Handlers must not import
an OTLP SDK.
"""

from __future__ import annotations

import os
import re
import time

import httpx
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from typing import Any, Protocol

from dw_timer import Timer

# CQRS ops are PascalCase names, never ids.
_OP = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
_STATIC = {
    "health": "health",
    "objects": "objects",
    "writein-crops": "writein_crops",
    "preview": "preview",
}


def cqrs_meter(path: str, http_method: str) -> str:
    """Meter identity is method.op. Path ids and query strings never enter the name."""
    method = (http_method or "GET").lower()
    segs = [s for s in (path or "").split("/") if s]
    if len(segs) >= 2 and segs[0] == "commands" and _OP.fullmatch(segs[1]):
        return f"command.{segs[1]}"
    if len(segs) >= 2 and segs[0] == "queries" and _OP.fullmatch(segs[1]):
        return f"query.{segs[1]}"
    if segs and segs[0] in _STATIC:
        return f"{method}.{_STATIC[segs[0]]}"
    return f"{method}.other"


async def observe_http(
    obs: Any,
    request: Any,
    call_next: Callable[..., Awaitable[Any]],
    log: Any | None = None,
) -> Any:
    """Timer marks the entry. Then mark success or error. Alert on the ratio."""
    name = cqrs_meter(request.url.path, request.method)
    try:
        with obs.time(name):
            response = await call_next(request)
    except Exception:
        obs.count(f"{name}.error", 1, status="500")
        if log is not None:
            log.log(f"{name} 500", level=3)
        raise
    status = getattr(response, "status_code", None)
    if status is not None and int(status) >= 400:
        obs.count(f"{name}.error", 1, status=str(status))
    elif status is not None:
        obs.count(f"{name}.success", 1, status=str(status))
    if status is not None and int(status) >= 500 and log is not None:
        log.log(f"{name} {status}", level=3)
    return response


class ObservabilityDriver(Protocol):
    def count(self, name: str, n: int = 1, **tags: str) -> None: ...

    @contextmanager
    def span(self, name: str, **tags: str) -> Iterator[None]: ...

    @contextmanager
    def time(self, name: str, **tags: str) -> Iterator[None]: ...


class NullObservabilityDriver:
    """Stub. Counts and spans vanish. Pytest default. No Grafana required."""

    def count(self, name: str, n: int = 1, **tags: str) -> None:
        del name, n, tags

    @contextmanager
    def span(self, name: str, **tags: str) -> Iterator[None]:
        del name, tags
        yield

    @contextmanager
    def time(self, name: str, **tags: str) -> Iterator[None]:
        del name, tags
        yield


class MemoryObservabilityDriver:
    """Harness fake. Same names as a live sink, no HTTP."""

    def __init__(self) -> None:
        self.counts: list[dict[str, Any]] = []
        self.spans: list[dict[str, Any]] = []
        self.timers: dict[str, Timer] = {}

    def count(self, name: str, n: int = 1, **tags: str) -> None:
        self.counts.append({"name": name, "n": n, "tags": dict(tags)})

    @contextmanager
    def span(self, name: str, **tags: str) -> Iterator[None]:
        rec = {"name": name, "tags": dict(tags)}
        self.spans.append(rec)
        yield

    @contextmanager
    def time(self, name: str, **tags: str) -> Iterator[None]:
        started = time.perf_counter_ns()
        try:
            yield
        finally:
            dur = time.perf_counter_ns() - started
            self.timers.setdefault(name, Timer()).update(dur)
            self.counts.append({"name": name, "n": 1, "tags": dict(tags)})
            self.spans.append({"name": name, "tags": dict(tags)})


class OtlpObservabilityDriver:
    """Optional live export. Failures are swallowed; paper still commits.

    Set ZTE_OTLP_URL (Tempo OTLP HTTP, often http://127.0.0.1:4318). Unset
    stays Null. This slice does not pull an OpenTelemetry SDK.
    """

    def __init__(self, base_url: str, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = client or httpx.Client()
        self.timers: dict[str, Timer] = {}

    def count(self, name: str, n: int = 1, **tags: str) -> None:
        try:
            self._client.post(
                f"{self.base_url}/v1/metrics",
                json={"name": name, "n": n, "tags": dict(tags)},
                timeout=0.5,
            )
        except Exception:
            return

    @contextmanager
    def span(self, name: str, **tags: str) -> Iterator[None]:
        del name, tags
        yield

    @contextmanager
    def time(self, name: str, **tags: str) -> Iterator[None]:
        started = time.perf_counter_ns()
        try:
            yield
        finally:
            dur = time.perf_counter_ns() - started
            timer = self.timers.setdefault(name, Timer())
            timer.update(dur)
            snap = timer.snapshot()
            try:
                self._client.post(
                    f"{self.base_url}/v1/metrics",
                    json={
                        "name": name,
                        "n": 1,
                        "duration_ns": dur,
                        "count": snap.count,
                        "p95": snap.p95,
                        "m1_rate": snap.m1_rate,
                        "m5_rate": snap.m5_rate,
                        "m15_rate": snap.m15_rate,
                        "tags": dict(tags),
                    },
                    timeout=0.5,
                )
            except Exception:
                return


def from_env() -> ObservabilityDriver:
    url = os.environ.get("ZTE_OTLP_URL", "").strip()
    if not url:
        return NullObservabilityDriver()
    return OtlpObservabilityDriver(url)
