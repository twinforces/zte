"""BusDriver meters omit payload ids. Redis is not required."""

from __future__ import annotations

from observability import MemoryObservabilityDriver
from bus import (
    MemoryBusDriver,
    NullBusDriver,
    ObservedBusDriver,
    RedisBusDriver,
    fanout,
    from_env,
    observe_bus,
)


def test_null_publish_swallows() -> None:
    NullBusDriver().publish("zte:image-set-ready", {"kind": "ready"})


def test_fanout_swallows_errors() -> None:
    class _Boom:
        def publish(self, stream: str, payload: dict) -> None:
            raise RuntimeError("bus down")

    fanout(_Boom(), "zte:image-set-ready", {"kind": "ready"})


def test_unknown_stream_rejected() -> None:
    try:
        MemoryBusDriver().publish("zte:secret-voter", {"id": "U-secret"})
        raise AssertionError("expected unknown stream")
    except ValueError as e:
        assert "unknown" in str(e)


def test_memory_records_without_redis() -> None:
    drv = MemoryBusDriver()
    drv.publish("zte:counter-jobs", {"kind": "count"})
    assert drv.messages[0]["stream"] == "zte:counter-jobs"


def test_observed_publish_meters_omit_payload_ids() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryBusDriver()
    drv = observe_bus(inner, obs)
    drv.publish("zte:image-set-ready", {"image_set_id": "set-secret", "U": "U-secret"})
    drv.publish("zte:canary-tokens", {"kind": "hour"})
    assert observe_bus(drv, obs) is drv
    assert isinstance(drv, ObservedBusDriver)
    names = [c["name"] for c in obs.counts]
    assert names == ["publish.BusDriver", "publish.BusDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    assert "U-secret" not in blob
    assert "zte:image-set-ready" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_publish_error_omits_payload() -> None:
    class _Boom:
        def publish(self, stream: str, payload: dict) -> None:
            raise RuntimeError("bus down")

    obs = MemoryObservabilityDriver()
    drv = observe_bus(_Boom(), obs)
    try:
        drv.publish("zte:counter-jobs", {"image_set_id": "set-secret"})
        raise AssertionError("expected boom")
    except RuntimeError:
        pass
    names = [c["name"] for c in obs.counts]
    assert "publish.BusDriver" in names
    assert "publish.BusDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_from_env_without_url_is_null(monkeypatch) -> None:
    monkeypatch.delenv("ZTE_REDIS_URL", raising=False)
    assert isinstance(from_env(), NullBusDriver)


def test_redis_xadd_payload_ids_are_not_meters() -> None:
    class _Fake:
        def __init__(self) -> None:
            self.adds: list[tuple[str, dict]] = []

        def xadd(self, stream: str, fields: dict) -> None:
            self.adds.append((stream, dict(fields)))

    obs = MemoryObservabilityDriver()
    fake = _Fake()
    inner = RedisBusDriver("redis://secret-host:6379/0", client=fake)
    drv = observe_bus(inner, obs)
    drv.publish("zte:counter-jobs", {"kind": "count", "image_set_id": "set-secret"})
    assert fake.adds[0][0] == "zte:counter-jobs"
    assert "set-secret" in fake.adds[0][1]["json"]
    names = [c["name"] for c in obs.counts]
    assert names == ["publish.BusDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    assert "secret-host" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_from_env_without_url_is_null(monkeypatch) -> None:
    monkeypatch.delenv("ZTE_REDIS_URL", raising=False)
    assert isinstance(from_env(), NullBusDriver)


def test_redis_xadd_payload_ids_are_not_meters() -> None:
    class _Fake:
        def __init__(self) -> None:
            self.adds: list[tuple[str, dict]] = []

        def xadd(self, stream: str, fields: dict) -> None:
            self.adds.append((stream, dict(fields)))

    obs = MemoryObservabilityDriver()
    fake = _Fake()
    inner = RedisBusDriver("redis://secret-host:6379/0", client=fake)
    drv = observe_bus(inner, obs)
    drv.publish("zte:counter-jobs", {"kind": "count", "image_set_id": "set-secret"})
    assert fake.adds[0][0] == "zte:counter-jobs"
    assert "set-secret" in fake.adds[0][1]["json"]
    names = [c["name"] for c in obs.counts]
    assert names == ["publish.BusDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    assert "secret-host" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
