"""Public bulletin board port.

OpenSearch is the live store. Tests inject MemoryBulletinBoard. The roll
stays on the ledger / DuckDB; this is a public copy of counts only.
"""

from __future__ import annotations

from typing import Protocol


class BulletinBoardDriver(Protocol):
    def publish(self, doc: dict) -> None: ...

    def latest(self, type_name: str) -> dict | None: ...


class ObservedBulletinBoard:
    """Meter identity is method.BulletinBoardDriver. Document ids are not tags."""

    def __init__(self, inner: BulletinBoardDriver, obs) -> None:
        self.inner = inner
        self.obs = obs

    def _call(self, method: str, fn):
        name = f"{method}.BulletinBoardDriver"
        try:
            with self.obs.time(name):
                return fn()
        except Exception:
            self.obs.count(f"{name}.error", 1)
            raise

    def publish(self, doc: dict) -> None:
        self._call("publish", lambda: self.inner.publish(doc))

    def latest(self, type_name: str) -> dict | None:
        return self._call("latest", lambda: self.inner.latest(type_name))


def observe_board(inner: BulletinBoardDriver, obs) -> BulletinBoardDriver:
    if isinstance(inner, ObservedBulletinBoard):
        return inner
    return ObservedBulletinBoard(inner, obs)


def bulletin_doc_id(doc: dict) -> str:
    """OpenSearch _id. Image sets must not clobber each other."""
    t = doc.get("@type") or ""
    base = DOC_IDS.get(t)
    if not base:
        raise ValueError(f"not a public bulletin type: {t}")
    extra = (
        doc.get("image_set_id")
        or doc.get("id")
        or doc.get("sample_id")
        or doc.get("crop_id")
        or doc.get("pair_id")
    )
    if t == "ZTE.VirtualShuffle" and doc.get("counter_id"):
        extra = f"{extra}:{doc['counter_id']}" if extra else str(doc["counter_id"])
    if t in ("ZTE.RLADiscrepancy", "ZTE.RLAPaperDisagreement") and doc.get("ballot_id"):
        extra = f"{extra}:{doc['ballot_id']}" if extra else str(doc["ballot_id"])
    if t == "ZTE.Mulligan" and doc.get("recorded_at"):
        extra = f"{extra}:{doc['recorded_at']}" if extra else str(doc["recorded_at"])
    if extra:
        return f"{base}:{extra}"
    return base


class MemoryBulletinBoard:
    """Harness fake. Same JSON as OpenSearch, no HTTP."""

    def __init__(self) -> None:
        self._latest: dict[str, dict] = {}
        self._by_id: dict[str, dict] = {}

    def publish(self, doc: dict) -> None:
        t = doc.get("@type")
        if not t:
            raise ValueError("bulletin document needs @type")
        if t not in PUBLIC_TYPES:
            raise ValueError(f"not a public bulletin type: {t}")
        rec = dict(doc)
        self._latest[t] = rec
        self._by_id[bulletin_doc_id(doc)] = rec

    def latest(self, type_name: str) -> dict | None:
        row = self._latest.get(type_name)
        return dict(row) if row else None

    def get(self, doc_id: str) -> dict | None:
        row = self._by_id.get(doc_id)
        return dict(row) if row else None


PUBLIC_TYPES = frozenset(
    {
        "ZTE.LastNameFrequencyReport",
        "ZTE.FirstNameFrequencyReport",
        "ZTE.PublicAggregates",
        "ZTE.PublishedImageSet",
        "ZTE.ObserverReportIndex",
        "ZTE.RLASample",
        "ZTE.CounterAgreement",
        "ZTE.CounterDisagreement",
        "ZTE.OccupancyWires",
        "ZTE.RLADiscrepancy",
        "ZTE.RLAPaperDisagreement",
        "ZTE.WriteInDisagreement",
        "ZTE.VirtualShuffle",
        "ZTE.Mulligan",
        "ZTE.RLASampleBias",
        "ZTE.OccupancyTamper",
        "ZTE.ScanDisagreement",
        "ZTE.JoinThrottleEvent",
    }
)

DOC_IDS = {
    "ZTE.LastNameFrequencyReport": "lastname-freq",
    "ZTE.FirstNameFrequencyReport": "firstname-freq",
    "ZTE.PublicAggregates": "public-aggregates",
    "ZTE.PublishedImageSet": "published-images",
    "ZTE.ObserverReportIndex": "observer-index",
    "ZTE.RLASample": "rla-sample",
    "ZTE.CounterAgreement": "counter-agreement",
    "ZTE.CounterDisagreement": "counter-disagreement",
    "ZTE.OccupancyWires": "occupancy-wires",
    "ZTE.RLADiscrepancy": "rla-discrepancy",
    "ZTE.RLAPaperDisagreement": "rla-paper-disagreement",
    "ZTE.WriteInDisagreement": "writein-disagreement",
    "ZTE.VirtualShuffle": "virtual-shuffle",
    "ZTE.Mulligan": "mulligan",
    "ZTE.RLASampleBias": "rla-sample-bias",
    "ZTE.OccupancyTamper": "occupancy-tamper",
    "ZTE.ScanDisagreement": "scan-disagreement",
    "ZTE.JoinThrottleEvent": "join-throttle",
}


def roll_documents(as_of: str, last_rows: list, first_rows: list, aggregates: dict) -> list[dict]:
    return [
        {
            "@type": "ZTE.LastNameFrequencyReport",
            "as_of": as_of,
            "rows": last_rows,
        },
        {
            "@type": "ZTE.FirstNameFrequencyReport",
            "as_of": as_of,
            "rows": first_rows,
        },
        {
            "@type": "ZTE.PublicAggregates",
            "as_of": as_of,
            **aggregates,
        },
    ]
