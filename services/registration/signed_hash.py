"""VVSG 2.0 TA3.2-E: one SHA-256 of which software this host would count with.

Empty binary is Don't Know, not a failed gather. Hex in clerk glass.
Not check.voting.works. Not an EAC sticker.
"""

from __future__ import annotations

import hashlib
import json

from system_id import occupancy_counters

NOTE = (
    "Hex of SHA-256 of canonical component hashes. Empty binary is Don't Know, "
    "not a failed gather. Not check.voting.works."
)


def canonical_report_sha256(obj: object) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def digest_input(
    counters: list[dict] | None = None,
    style_hashes: list[dict] | None = None,
) -> dict:
    rows = counters if counters is not None else occupancy_counters()
    return {
        "product": "ZTE",
        "components": [
            {
                "name": c["name"],
                "language": c["language"],
                "source_sha256": c.get("source_sha256"),
                "binary_sha256": c.get("binary_sha256"),
            }
            for c in rows
        ],
        "style_hashes": [
            {"id": s["id"], "yaml_sha256": s["yaml_sha256"]} for s in (style_hashes or [])
        ],
    }


def signed_hash_validation(
    style_hashes: list[dict] | None = None,
    counters: list[dict] | None = None,
) -> dict:
    rows = counters if counters is not None else occupancy_counters()
    payload = digest_input(rows, style_hashes)
    missing = [c["name"] for c in payload["components"] if not c.get("binary_sha256")]
    return {
        "@type": "ZTE.SignedHashValidation",
        "standard": "VVSG 2.0 TA3.2-E",
        "product": "ZTE",
        "report_sha256": canonical_report_sha256(payload),
        "components": payload["components"],
        "style_hashes": payload["style_hashes"],
        "dont_know_binaries": missing,
        "note": NOTE,
    }
