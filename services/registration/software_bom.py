"""VVSG 2.0 3.2-D installed software list. Empty binary is Don't Know."""

from __future__ import annotations

import sys
from typing import Any

from system_id import occupancy_counters

STANDARD = "VVSG 2.0 3.2-D"


def software_inventory(
    counters: list[dict] | None = None,
    runtime: str | None = None,
    ledger: str | None = None,
    fabric_version: str | None = None,
) -> dict[str, Any]:
    rows = counters if counters is not None else occupancy_counters()
    items = []
    missing = []
    for c in rows:
        binary = c.get("binary_sha256")
        if not binary:
            missing.append(c["name"])
        items.append(
            {
                "name": c["name"],
                "language": c.get("language"),
                "kind": "occupancy_counter",
                "source_sha256": c.get("source_sha256"),
                "binary_sha256": binary,
                "dont_know_binary": not binary,
            }
        )
    items.append(
        {
            "name": "python",
            "language": "Python",
            "kind": "harness_runtime",
            "version": runtime or sys.version.split()[0],
            "dont_know_binary": False,
        }
    )
    return {
        "@type": "ZTE.SoftwareInventory",
        "standard": STANDARD,
        "item_count": len(items),
        "ledger": ledger,
        "fabric_version": fabric_version,
        "dont_know_binaries": missing,
        "note": "Installed software we can name. Empty binary is Don't Know. Not an EAC sticker. 3.2-E hex is SignedHashValidation.",
        "items": items,
    }
