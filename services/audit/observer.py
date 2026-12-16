"""Observer/captain intake. Evidence, not a veto. Full text is permissioned."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from uuidv7 import uuidv7


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def observer_report(
    *,
    precinct_id: str,
    party_id: str,
    text: str,
    submitted_at: str | None = None,
    report_id: str | None = None,
    category: str | None = None,
) -> dict:
    rec = {
        "@type": "ZTE.ObserverReport",
        "id": report_id or uuidv7(),
        "precinct_id": precinct_id,
        "party_id": party_id,
        "text": text,
        "submitted_at": submitted_at or utc_now(),
    }
    if category:
        rec["category"] = category
    return rec


def public_index(reports: list[dict], *, as_of: str) -> dict:
    """Counts only. No names, no narrative, no voter ids."""
    counts = Counter()
    for r in reports:
        counts[(r.get("precinct_id") or "", r.get("party_id") or "")] += 1
    rows = [
        {"precinct_id": p, "party_id": party, "count": n}
        for (p, party), n in sorted(counts.items())
    ]
    return {
        "@type": "ZTE.ObserverReportIndex",
        "as_of": as_of,
        "rows": rows,
        "report_count": len(reports),
    }
