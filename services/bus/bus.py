"""BusDriver: Redis Streams fan-out. Not the ledger. Not CQRS.

Default is Null. Pytest uses Memory. Live Redis is later.
Handlers must not import a Redis client.
"""

from __future__ import annotations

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
