"""OccupancyDriver: agreed occupancy bits. RLA reads this, not a clerk CVR."""

from __future__ import annotations

import os
from typing import Any, Protocol

from agree import utc_now
from nist_out import canonical_sha256


def occupancy_wires_doc(
    image_set_id: str, wires: list[dict], *, as_of: str | None = None
) -> dict:
    """Public occupancy copy. Hash is order-independent so a restack is not DETECTED."""
    canonical = sorted(
        wires, key=lambda w: (w.get("ballot_id") or "", w.get("id") or "")
    )
    return {
        "@type": "ZTE.OccupancyWires",
        "image_set_id": image_set_id,
        "wires": list(wires),
        "wires_sha256": canonical_sha256(canonical),
        "as_of": as_of or utc_now(),
    }


class OccupancyDriver(Protocol):
    def agreement_status(self, image_set_id: str) -> str | None: ...

    def agreed_wire(self, image_set_id: str, ballot_id: str) -> dict | None: ...

    def agreed_wires(self, image_set_id: str) -> list[dict] | None: ...


class ObservedOccupancyDriver:
    """Meter identity is method.OccupancyDriver. Ballot ids are not tags."""

    def __init__(self, inner: OccupancyDriver, obs: Any) -> None:
        self.inner = inner
        self.obs = obs

    def _call(self, method: str, fn: Any) -> Any:
        name = f"{method}.OccupancyDriver"
        try:
            with self.obs.time(name):
                return fn()
        except Exception:
            self.obs.count(f"{name}.error", 1)
            raise

    def agreement_status(self, image_set_id: str) -> str | None:
        return self._call(
            "agreement_status", lambda: self.inner.agreement_status(image_set_id)
        )

    def agreed_wire(self, image_set_id: str, ballot_id: str) -> dict | None:
        return self._call(
            "agreed_wire",
            lambda: self.inner.agreed_wire(image_set_id, ballot_id),
        )

    def agreed_wires(self, image_set_id: str) -> list[dict] | None:
        return self._call("agreed_wires", lambda: self.inner.agreed_wires(image_set_id))

    def put_agreed(self, image_set_id: str, wires: list[dict]) -> None:
        put = getattr(self.inner, "put_agreed", None)
        if put is None:
            raise AttributeError("put_agreed")
        self._call("put_agreed", lambda: put(image_set_id, wires))

    def put_disagreed(self, image_set_id: str) -> None:
        put = getattr(self.inner, "put_disagreed", None)
        if put is None:
            raise AttributeError("put_disagreed")
        self._call("put_disagreed", lambda: put(image_set_id))


def observe_occupancy(inner: OccupancyDriver, obs: Any) -> OccupancyDriver:
    if isinstance(inner, ObservedOccupancyDriver):
        return inner
    return ObservedOccupancyDriver(inner, obs)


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


class HttpOccupancyDriver:
    """Audit GET /queries/OccupancyWires on counting. No clerk body. No shared map."""

    def __init__(self, get: Any) -> None:
        self._get = get

    @classmethod
    def from_url(cls, base_url: str) -> HttpOccupancyDriver:
        import httpx

        client = httpx.Client(base_url=base_url.rstrip("/"), timeout=10.0)
        return cls(lambda path, params: client.get(path, params=params))

    def _query(self, image_set_id: str) -> tuple[int, dict]:
        r = self._get("/queries/OccupancyWires", {"id": image_set_id})
        try:
            body = r.json()
        except Exception:
            body = {}
        if not isinstance(body, dict):
            body = {}
        return r.status_code, body

    def _payload(self, image_set_id: str) -> tuple[str | None, list[dict] | None]:
        code, body = self._query(image_set_id)
        if code != 200:
            if body.get("code") == "counter_disagreement":
                return "disagreed", None
            return None, None
        doc = body.get("body") or {}
        wires = doc.get("wires")
        if not isinstance(wires, list):
            return None, None
        claimed = doc.get("wires_sha256")
        if claimed:
            expect = occupancy_wires_doc(image_set_id, wires)["wires_sha256"]
            if claimed != expect:
                return "tampered", None
        return "agreed", wires

    def agreement_status(self, image_set_id: str) -> str | None:
        st, _ = self._payload(image_set_id)
        return st

    def agreed_wires(self, image_set_id: str) -> list[dict] | None:
        _, wires = self._payload(image_set_id)
        return wires

    def agreed_wire(self, image_set_id: str, ballot_id: str) -> dict | None:
        wires = self.agreed_wires(image_set_id)
        if wires is None:
            return None
        for w in wires:
            if (w or {}).get("ballot_id") == ballot_id:
                return w
        return None


def from_env(obs: Any | None = None) -> OccupancyDriver:
    url = os.environ.get("ZTE_COUNTING_URL", "").strip()
    inner: OccupancyDriver
    if url:
        inner = HttpOccupancyDriver.from_url(url)
    else:
        inner = MemoryOccupancy()
    if obs is None:
        return inner
    return observe_occupancy(inner, obs)
