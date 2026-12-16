"""Agree three occupancy reports. Do not interpret marks. Do not average."""

from __future__ import annotations

from datetime import datetime, timezone

from uuidv7 import uuidv7


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def occupancy_fingerprint(wires: list[dict]) -> tuple:
    rows = []
    for w in wires:
        marks = tuple(
            sorted(
                (m["option_id"], m["state"])
                for m in (w.get("marks") or [])
            )
        )
        rows.append((w.get("ballot_id") or "", marks))
    return tuple(sorted(rows))


def compare_occupancy(
    reports: list[dict],
    *,
    image_set_id: str | None = None,
    decided_at: str | None = None,
) -> dict:
    """reports: [{counter_id, wires: [WireBallot, ...]}, ...] length 3."""
    if len(reports) != 3:
        raise ValueError("agreement needs exactly three counters")
    ids = [r["counter_id"] for r in reports]
    if len(set(ids)) != 3:
        raise ValueError("counter_ids must be distinct")
    fps = [occupancy_fingerprint(r.get("wires") or []) for r in reports]
    agreed = len(set(fps)) == 1
    stamp = decided_at or utc_now()
    set_id = image_set_id or uuidv7()
    agreement = {
        "@type": "ZTE.CounterAgreement",
        "image_set_id": set_id,
        "status": "agreed" if agreed else "disagreed",
        "counter_ids": ids,
        "decided_at": stamp,
    }
    if agreed:
        return {"agreement": agreement, "disagreement": None}
    return {
        "agreement": agreement,
        "disagreement": {
            "@type": "ZTE.CounterDisagreement",
            "image_set_id": set_id,
            "counter_ids": ids,
            "summary": "occupancy WireBallot marks differ; no silent average",
            "detected_at": stamp,
        },
    }
