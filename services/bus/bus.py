"""BusDriver: Redis Streams fan-out. Not the ledger. Not CQRS.

Default is Null. Pytest uses Memory. Live Redis is ZTE_REDIS_URL.
Handlers must not import a Redis client.
"""

from __future__ import annotations

import json
import os
from typing import Any, Protocol

STREAMS = frozenset(
    {
        "zte:image-set-ready",
        "zte:counter-jobs",
        "zte:canary-tokens",
    }
)


class BusDriver(Protocol):
    def publish(self, stream: str, payload: dict) -> None: ...


def _require_stream(stream: str) -> str:
    if stream not in STREAMS:
        raise ValueError("unknown stream")
    return stream


class NullBusDriver:
    """Stub. Fan-out vanishes. Pytest default. No Redis required."""

    def publish(self, stream: str, payload: dict) -> None:
        _require_stream(stream)
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")


class RedisBusDriver:
    """Live Redis Streams. Pytest injects a fake client. Handlers never import redis."""

    def __init__(self, url: str, client: Any | None = None) -> None:
        self.url = url
        self._client = client

    def _redis(self) -> Any:
        if self._client is None:
            import redis  # type: ignore

            self._client = redis.Redis.from_url(self.url)
        return self._client

    def publish(self, stream: str, payload: dict) -> None:
        _require_stream(stream)
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")
        self._redis().xadd(
            stream,
            {"json": json.dumps(payload, separators=(",", ":"))},
        )


class MemoryBusDriver:
    """Harness fake. Same stream names, no Redis."""

    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []

    def publish(self, stream: str, payload: dict) -> None:
        _require_stream(stream)
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")
        self.messages.append({"stream": stream, "payload": dict(payload)})


class ObservedBusDriver:
    """Meter identity is publish.BusDriver. Stream names are the series. Ids are not tags."""

    def __init__(self, inner: BusDriver, obs: Any) -> None:
        self.inner = inner
        self.obs = obs

    def publish(self, stream: str, payload: dict) -> None:
        try:
            with self.obs.time("publish.BusDriver"):
                return self.inner.publish(stream, payload)
        except Exception:
            self.obs.count("publish.BusDriver.error", 1)
            raise


def observe_bus(inner: BusDriver, obs: Any) -> BusDriver:
    if isinstance(inner, ObservedBusDriver):
        return inner
    return ObservedBusDriver(inner, obs)


def fanout(bus: BusDriver, stream: str, payload: dict) -> None:
    """Export failure must not unwind a command."""
    try:
        bus.publish(stream, payload)
    except Exception:
        return


def from_env() -> BusDriver:
    """Unset ZTE_REDIS_URL stays Null. Missing redis package stays Null."""
    url = os.environ.get("ZTE_REDIS_URL", "").strip()
    if not url:
        return NullBusDriver()
    try:
        import redis  # noqa: F401
    except Exception:
        return NullBusDriver()
    return RedisBusDriver(url)
