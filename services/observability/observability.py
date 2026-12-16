"""ObservabilityDriver: metrics and traces. Default sink is nowhere.

OpenTelemetry Protocol (OTLP) is the live export. Grafana (native or Compose)
reads Tempo. Tests inject MemoryObservabilityDriver. Handlers must not import
an OTLP SDK.
"""

from __future__ import annotations

import os
import re

import httpx
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from typing import Any, Protocol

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
) -> Any:
    """One CQRS HTTP meter. Handlers do not call count/span themselves."""
    name = cqrs_meter(request.url.path, request.method)
    with obs.span(name):
        response = await call_next(request)
    status = getattr(response, "status_code", None)
    if status is None:
        obs.count(name, 1)
    else:
        obs.count(name, 1, status=str(status))
    return response


class ObservabilityDriver(Protocol):
    def count(self, name: str, n: int = 1, **tags: str) -> None: ...

    @contextmanager
    def span(self, name: str, **tags: str) -> Iterator[None]: ...


class NullObservabilityDriver:
    """Stub. Counts and spans vanish. Pytest default. No Grafana required."""

    def count(self, name: str, n: int = 1, **tags: str) -> None:
        del name, n, tags

    @contextmanager
    def span(self, name: str, **tags: str) -> Iterator[None]:
        del name, tags
        yield


class MemoryObservabilityDriver:
    """Harness fake. Same names as a live sink, no HTTP."""

    def __init__(self) -> None:
        self.counts: list[dict[str, Any]] = []
        self.spans: list[dict[str, Any]] = []

    def count(self, name: str, n: int = 1, **tags: str) -> None:
        self.counts.append({"name": name, "n": n, "tags": dict(tags)})

    @contextmanager
    def span(self, name: str, **tags: str) -> Iterator[None]:
        rec = {"name": name, "tags": dict(tags)}
        self.spans.append(rec)
        yield


class OtlpObservabilityDriver:
    """Optional live export. Failures are swallowed; paper still commits.

    Set ZTE_OTLP_URL (Tempo OTLP HTTP, often http://127.0.0.1:4318). Unset
    stays Null. This slice does not pull an OpenTelemetry SDK.
    """

    def __init__(self, base_url: str, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = client or httpx.Client()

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


def from_env() -> ObservabilityDriver:
    url = os.environ.get("ZTE_OTLP_URL", "").strip()
    if not url:
        return NullObservabilityDriver()
    return OtlpObservabilityDriver(url)
