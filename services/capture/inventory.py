"""Box / card inventory from committed sheets.

Hopper or tote, ScanStation, pass, unique Us. Not scanner contest totals.
"""

from __future__ import annotations

import hashlib
import json


def _s(value: object, default: str = "") -> str:
    text = str(value or "").strip()
    return text or default


def stamp_inventory(
    commit: dict,
    *,
    container_id: object = None,
    device_id: object = None,
    scan_pass: object = None,
) -> dict:
    """Attach tote / ScanStation / pass on the commitment. Does not count races."""
    commit["container_id"] = _s(container_id, "unboxed")
    commit["device_id"] = _s(device_id, "lab-hopper")
    commit["scan_pass"] = _s(scan_pass, "1")
    return commit


def printed_code_of(commit: dict) -> str:
    wire = commit.get("wire") if isinstance(commit.get("wire"), dict) else {}
    return _s(wire.get("ballot_id") or commit.get("pair_id"))


def box_key(commit: dict) -> tuple[str, str, str]:
    return (
        _s(commit.get("container_id"), "unboxed"),
        _s(commit.get("device_id"), "lab-hopper"),
        _s(commit.get("scan_pass"), "1"),
    )


def card_inventory(commitments: list, *, container_id: str | None = None) -> dict:
    """Public rollup: sheets per tote and ScanStation. Never contest totals."""
    grouped: dict[tuple[str, str, str], dict] = {}
    for commit in commitments:
        tote, device, passing = box_key(commit)
        if container_id and tote != container_id:
            continue
        key = (tote, device, passing)
        box = grouped.get(key)
        if box is None:
            box = {
                "@type": "ZTE.CardBox",
                "container_id": tote,
                "device_id": device,
                "scan_pass": passing,
                "sheet_count": 0,
                "printed_codes": [],
                "pair_ids": [],
            }
            grouped[key] = box
        u = printed_code_of(commit)
        pair = _s(commit.get("pair_id") or u)
        box["sheet_count"] += 1
        if u and u not in box["printed_codes"]:
            box["printed_codes"].append(u)
        if pair and pair not in box["pair_ids"]:
            box["pair_ids"].append(pair)
    boxes = [grouped[k] for k in sorted(grouped)]
    return {
        "@type": "ZTE.CardInventory",
        "boxes": boxes,
        "sheet_count": sum(b["sheet_count"] for b in boxes),
        "box_count": len(boxes),
    }


def wire_sha256(wire: dict | None) -> str:
    payload = {
        "ballot_id": (wire or {}).get("ballot_id") or (wire or {}).get("id") or "",
        "marks": sorted(
            [
                {
                    "option_id": str((m or {}).get("option_id") or ""),
                    "state": str((m or {}).get("state") or ""),
                }
                for m in ((wire or {}).get("marks") or [])
                if isinstance(m, dict)
            ],
            key=lambda r: r["option_id"],
        ),
    }
    blob = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()


def logic_and_accuracy(commitments: list) -> dict:
    """Published L&A object: hashes of occupancy wires, not a results tape."""
    sheets = []
    all_no_mark = True
    digest = hashlib.sha256()
    for commit in commitments:
        wire = commit.get("wire") if isinstance(commit.get("wire"), dict) else {}
        sha = wire_sha256(wire)
        digest.update(bytes.fromhex(sha))
        marks = wire.get("marks") or []
        if any(str((m or {}).get("state") or "") == "mark" for m in marks):
            all_no_mark = False
        sheets.append(
            {
                "printed_code": printed_code_of(commit),
                "wire_sha256": sha,
            }
        )
    report_sha = digest.hexdigest() if sheets else hashlib.sha256(b"").hexdigest()
    kind = "zero" if (not sheets or all_no_mark) else "test_deck"
    return {
        "@type": "ZTE.LogicAndAccuracyReport",
        "kind": kind,
        "zero": bool(not sheets or all_no_mark),
        "sheet_count": len(sheets),
        "report_sha256": report_sha,
        "sheets": sheets,
    }
