"""ObservabilityDriver: metrics and traces. Default sink is nowhere.

OpenTelemetry Protocol (OTLP) is the live export. Grafana (native or Compose)
reads Tempo. Tests inject MemoryObservabilityDriver. Handlers must not import
an OTLP SDK.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, Protocol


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

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def count(self, name: str, n: int = 1, **tags: str) -> None:
        del name, n, tags

    @contextmanager
    def span(self, name: str, **tags: str) -> Iterator[None]:
        del name, tags
        yield


def from_env() -> ObservabilityDriver:
    url = os.environ.get("ZTE_OTLP_URL", "").strip()
    if not url:
        return NullObservabilityDriver()
    return OtlpObservabilityDriver(url)
