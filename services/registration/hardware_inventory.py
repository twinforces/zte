"""VVSG 14.3-C bill of materials plus NIST SP 800-53 CM-8 / CM-2 / CM-3.

Typed walk facts. Photo is evidence (png_sha256), not OCR. Empty firmware
is Don't Know, not a failed gather. SNMP GET is optional later.
"""

from __future__ import annotations

from typing import Any

from config_probe import canonical_facts

STANDARD = (
    "VVSG 2.0 14.3-C / 3.2-E; NIST SP 800-53 CM-8 CM-2 CM-3; SP 800-128"
)

BOM = ("product", "manufacturer", "model", "version", "platform")
CM8 = ("serial", "location", "owner")
HASHES = ("source_sha256", "binary_sha256", "png_sha256")


def _cell(facts: dict, key: str) -> str | None:
    text = str((facts or {}).get(key) or "").strip()
    return text or None


def item_from_probe(probe: dict | None) -> dict[str, Any]:
    row = probe or {}
    obs = canonical_facts(row.get("observed") or {})
    exp = canonical_facts(row.get("expected") or {})
    facts = obs or exp
    item = {
        "@type": "ZTE.HardwareComponent",
        "device_id": row.get("device_id"),
        "component_name": _cell(facts, "product"),
        "manufacturer": _cell(facts, "manufacturer"),
        "model": _cell(facts, "model") or _cell(facts, "product"),
        "version": _cell(facts, "version") or _cell(facts, "firmware"),
        "platform": _cell(facts, "platform"),
        "serial": _cell(facts, "serial"),
        "location": _cell(facts, "location"),
        "owner": _cell(facts, "owner"),
        "firmware": _cell(facts, "firmware"),
        "sysDescr": _cell(facts, "sysDescr"),
        "sysObjectID": _cell(facts, "sysObjectID"),
        "source_sha256": _cell(facts, "source_sha256"),
        "binary_sha256": _cell(facts, "binary_sha256"),
        "png_sha256": _cell(facts, "png_sha256"),
        "status": row.get("status"),
        "expected_sha256": row.get("expected_sha256"),
        "observed_sha256": row.get("observed_sha256"),
        "sign_off": row.get("sign_off"),
        "dont_know_firmware": _cell(facts, "firmware") is None,
    }
    return item


def hardware_inventory(probes: dict | None) -> dict[str, Any]:
    items = []
    for did in sorted((probes or {}).keys()):
        items.append(item_from_probe(probes[did]))
    return {
        "@type": "ZTE.HardwareInventory",
        "standard": STANDARD,
        "item_count": len(items),
        "items": items,
    }
