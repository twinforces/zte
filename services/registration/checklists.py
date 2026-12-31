"""Phase checklists: product template plus county overlay. Overlay is data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONTRACTS = Path(__file__).resolve().parents[2] / "docs" / "contracts"
TEMPLATE_PATH = CONTRACTS / "phase-checklists.json"
OVERLAY_DIR = CONTRACTS / "overlays"

PHASE_IDS = (
    "pre_election",
    "logic_and_accuracy",
    "poll_worker",
    "election_night",
    "retain_remove",
)


class ChecklistError(ValueError):
    """Unknown overlay, phase, or item."""


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def load_template(path: Path | None = None) -> dict:
    return _load_json(path or TEMPLATE_PATH)


def overlay_path(overlay_id: str) -> Path:
    name = str(overlay_id or "").strip().lower()
    if not name or name == "product":
        raise ChecklistError("product is the template, not an overlay")
    if any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789-" for ch in name):
        raise ChecklistError("overlay id is data, not a path")
    return OVERLAY_DIR / f"phase-checklists-{name}.json"


def load_overlay(overlay_id: str) -> dict:
    path = overlay_path(overlay_id)
    if not path.is_file():
        raise ChecklistError(f"unknown overlay {overlay_id}")
    doc = _load_json(path)
    if str(doc.get("overlay_id") or "") != str(overlay_id).strip().lower():
        raise ChecklistError("overlay_id inside the file must match")
    return doc


def _copy_item(item: dict, *, source: str) -> dict:
    return {
        "id": str(item.get("id") or "").strip(),
        "text": str(item.get("text") or "").strip(),
        "source": source,
    }


def merge_overlay(template: dict | None = None, overlay: dict | None = None) -> dict:
    """County overlay adds, replaces text, or hides items. It does not fork phases."""
    tmpl = template if template is not None else load_template()
    overlay_id = "product"
    label = str(tmpl.get("label") or "Product")
    hidden: set[tuple[str, str]] = set()
    phases_out: list[dict] = []
    by_phase = {str(p.get("id")): p for p in (tmpl.get("phases") or [])}

    ov = overlay or {}
    if ov:
        overlay_id = str(ov.get("overlay_id") or "").strip().lower() or "overlay"
        label = str(ov.get("label") or overlay_id)
    ov_phases = ov.get("phases") if isinstance(ov.get("phases"), dict) else {}

    for pid in PHASE_IDS:
        src = by_phase.get(pid) or {"id": pid, "label": pid, "items": []}
        mut = ov_phases.get(pid) if isinstance(ov_phases.get(pid), dict) else {}
        hide = {str(x).strip() for x in (mut.get("hide") or []) if str(x).strip()}
        replace = mut.get("replace") if isinstance(mut.get("replace"), dict) else {}
        items: list[dict] = []
        seen: set[str] = set()
        for raw in src.get("items") or []:
            iid = str((raw or {}).get("id") or "").strip()
            if not iid:
                continue
            if iid in hide:
                hidden.add((pid, iid))
                continue
            item = _copy_item(raw, source="product")
            repl = replace.get(iid)
            if isinstance(repl, dict) and str(repl.get("text") or "").strip():
                item["text"] = str(repl.get("text")).strip()
                item["source"] = overlay_id
            items.append(item)
            seen.add(iid)
        for raw in mut.get("add") or []:
            if not isinstance(raw, dict):
                continue
            item = _copy_item(raw, source=overlay_id)
            if not item["id"] or item["id"] in seen:
                continue
            items.append(item)
            seen.add(item["id"])
        phases_out.append(
            {
                "id": pid,
                "label": str(src.get("label") or pid),
                "item_count": len(items),
                "items": items,
            }
        )

    return {
        "@type": "ZTE.PhaseChecklists",
        "overlay_id": overlay_id,
        "label": label,
        "phase_count": len(phases_out),
        "item_count": sum(p["item_count"] for p in phases_out),
        "hidden_count": len(hidden),
        "phases": phases_out,
    }


def resolve_item(merged: dict, phase_id: str, item_id: str) -> dict:
    pid = str(phase_id or "").strip()
    iid = str(item_id or "").strip()
    if pid not in PHASE_IDS:
        raise ChecklistError("unknown phase")
    for phase in merged.get("phases") or []:
        if phase.get("id") != pid:
            continue
        for item in phase.get("items") or []:
            if item.get("id") == iid:
                return item
        raise ChecklistError("unknown or hidden item")
    raise ChecklistError("unknown phase")


def check_key(overlay_id: str, precinct_id: str, phase_id: str, item_id: str) -> str:
    return "|".join(
        [
            str(overlay_id or "product"),
            str(precinct_id or "*"),
            str(phase_id or ""),
            str(item_id or ""),
        ]
    )


def apply_checks(merged: dict, checks: dict[str, dict], *, precinct_id: str = "*") -> dict:
    """Attach the latest check fact. A tick is who/when, not proof the work happened."""
    overlay_id = str(merged.get("overlay_id") or "product")
    precinct = str(precinct_id or "*").strip() or "*"
    out_phases = []
    remaining = 0
    checked_n = 0
    for phase in merged.get("phases") or []:
        items = []
        for item in phase.get("items") or []:
            key = check_key(overlay_id, precinct, phase["id"], item["id"])
            fact = checks.get(key) if isinstance(checks, dict) else None
            row = dict(item)
            if fact and fact.get("checked"):
                row["checked"] = True
                row["check"] = {
                    "actor_key_id": fact.get("actor_key_id"),
                    "at": fact.get("at"),
                    "why": fact.get("why") or "",
                }
                checked_n += 1
            else:
                row["checked"] = False
                row["check"] = None
                remaining += 1
            items.append(row)
        done = sum(1 for i in items if i.get("checked"))
        out_phases.append(
            {
                **phase,
                "items": items,
                "checked_count": done,
                "remaining_count": len(items) - done,
            }
        )
    return {
        **merged,
        "precinct_id": precinct,
        "checked_count": checked_n,
        "remaining_count": remaining,
        "phases": out_phases,
        "note": "A checked box is a named claim. It is not proof. False ticks are DETECTED.",
    }


def public_checklists(
    *,
    overlay_id: str | None = None,
    precinct_id: str = "*",
    checks: dict[str, dict] | None = None,
    template: dict | None = None,
) -> dict:
    overlay = None
    oid = str(overlay_id or "").strip().lower()
    if oid and oid != "product":
        overlay = load_overlay(oid)
    merged = merge_overlay(template if template is not None else load_template(), overlay)
    return apply_checks(merged, checks or {}, precinct_id=precinct_id)
