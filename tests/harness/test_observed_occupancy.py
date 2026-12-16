"""OccupancyDriver meters are method.op. Ballot ids are not series."""

from __future__ import annotations

from observability import MemoryObservabilityDriver
from occupancy import MemoryOccupancy, ObservedOccupancyDriver


def test_observed_occupancy_meters_without_ids() -> None:
    inner = MemoryOccupancy()
    inner.put_agreed(
        "set-obs",
        [{"ballot_id": "U-secret", "boxes": [{"id": "b1", "marked": True}]}],
    )
    obs = MemoryObservabilityDriver()
    drv = ObservedOccupancyDriver(inner, obs)
    assert drv.agreement_status("set-obs") == "agreed"
    assert drv.agreed_wire("set-obs", "U-secret") is not None
    assert drv.agreed_wires("set-obs")
    names = [c["name"] for c in obs.counts]
    assert names == [
        "agreement_status.OccupancyDriver",
        "agreed_wire.OccupancyDriver",
        "agreed_wires.OccupancyDriver",
    ]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "U-secret" not in blob
    assert "set-obs" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
