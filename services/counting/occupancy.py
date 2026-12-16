"""Agreed occupancy bits. RLA reads this, not a clerk-supplied CVR wire."""

from __future__ import annotations


class MemoryOccupancy:
    """Harness and in-process counting. Status is agreed / disagreed / missing."""

    def __init__(self) -> None:
        self._status: dict[str, str] = {}
        self._wires: dict[str, dict[str, dict]] = {}

    def put_agreed(self, image_set_id: str, wires: list[dict]) -> None:
        by_u = {}
        for w in wires:
            uid = w.get("ballot_id") or ""
            if uid:
                by_u[uid] = w
        self._wires[image_set_id] = by_u
        self._status[image_set_id] = "agreed"

    def put_disagreed(self, image_set_id: str) -> None:
        self._status[image_set_id] = "disagreed"

    def agreement_status(self, image_set_id: str) -> str | None:
        return self._status.get(image_set_id)

    def agreed_wire(self, image_set_id: str, ballot_id: str) -> dict | None:
        if self._status.get(image_set_id) != "agreed":
            return None
        return (self._wires.get(image_set_id) or {}).get(ballot_id)

    def agreed_wires(self, image_set_id: str) -> list[dict] | None:
        if self._status.get(image_set_id) != "agreed":
            return None
        return list((self._wires.get(image_set_id) or {}).values())
