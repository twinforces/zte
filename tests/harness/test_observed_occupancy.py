"""OccupancyDriver meters are method.op. Ballot ids are not series."""

from __future__ import annotations

from observability import MemoryObservabilityDriver
from occupancy import MemoryOccupancy, ObservedOccupancyDriver


def test_observed_occupancy_meters_without_ids() -> None:
    inner = MemoryOccupancy()
    obs = MemoryObservabilityDriver()
    drv = ObservedOccupancyDriver(inner, obs)
    drv.put_agreed(
        "set-obs",
        [{"ballot_id": "U-secret", "boxes": [{"id": "b1", "marked": True}]}],
    )
    assert drv.agreement_status("set-obs") == "agreed"
    assert drv.agreed_wire("set-obs", "U-secret") is not None
    assert drv.agreed_wires("set-obs")
    drv.put_disagreed("set-other")
    names = [c["name"] for c in obs.counts]
    assert names == [
        "put_agreed.OccupancyDriver",
        "agreement_status.OccupancyDriver",
        "agreed_wire.OccupancyDriver",
        "agreed_wires.OccupancyDriver",
        "put_disagreed.OccupancyDriver",
    ]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "U-secret" not in blob
    assert "set-obs" not in blob
    assert "set-other" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_occupancy_agreed_wire_error_omits_ids() -> None:
    class _Boom:
        def agreed_wire(self, image_set_id: str, ballot_id: str):
            raise RuntimeError("counting down")

    obs = MemoryObservabilityDriver()
    drv = ObservedOccupancyDriver(_Boom(), obs)
    try:
        drv.agreed_wire("set-secret", "U-secret")
        raise AssertionError("expected boom")
    except RuntimeError:
        pass
    names = [c["name"] for c in obs.counts]
    assert "agreed_wire.OccupancyDriver" in names
    assert "agreed_wire.OccupancyDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    assert "U-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_occupancy_get_error_omits_set_id() -> None:
    class _Boom:
        def agreed_wires(self, image_set_id: str):
            raise RuntimeError("counting down")

    obs = MemoryObservabilityDriver()
    drv = ObservedOccupancyDriver(_Boom(), obs)
    try:
        drv.agreed_wires("set-secret")
        raise AssertionError("expected boom")
    except RuntimeError:
        pass
    names = [c["name"] for c in obs.counts]
    assert "agreed_wires.OccupancyDriver" in names
    assert "agreed_wires.OccupancyDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
