"""Box / card inventory from committed sheets.

Hopper or tote, ScanStation, pass, unique Us. Not scanner contest totals.
"""

from __future__ import annotations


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
