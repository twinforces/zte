"""Government-derived street rows for the fake comic-book roll.

Live source is the Addresses table in irs990.duckdb (colocator LL:/PO:/BOGUS:).
Pytest uses vendored JSON so CI does not need that volume. Nationwide, not
Lane County only: one row per two-word catalog name.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "harness" / "testdata" / "lane_irs990_addresses.json"
COMIC_FIXTURE = ROOT / "tests" / "harness" / "testdata" / "comic_irs990_addresses.json"
IRS990_DUCKDB = Path("/Volumes/Insurrection/990data/irs990.duckdb")

STREET_NUM = re.compile(r"^(\d+[A-Za-z]?)\s+(.+)$")


def load_lane_addresses(path: Path | None = None) -> list[dict]:
    p = path or FIXTURE
    rows = json.loads(p.read_text(encoding="utf-8"))
    return [normalize_address(r) for r in rows]


def load_comic_addresses(path: Path | None = None) -> list[dict]:
    """One nationwide row per two-word comic catalog name."""
    p = path or COMIC_FIXTURE
    rows = json.loads(p.read_text(encoding="utf-8"))
    return [normalize_address(r) for r in rows]


def colocator_kind(colocator: str | None) -> str:
    raw = (colocator or "").strip()
    if raw.startswith("LL:"):
        return "ll"
    if raw.startswith("PO:"):
        return "po"
    if raw.startswith("BOGUS:"):
        return "bogus"
    return "other"


def split_street(line: str) -> tuple[str, str]:
    s = (line or "").strip()
    m = STREET_NUM.match(s)
    if m:
        return m.group(1), m.group(2)
    return "", s


def normalize_address(row: dict) -> dict:
    number, street = split_street(row.get("address_line1") or "")
    colocator = row.get("colocator") or ""
    return {
        **row,
        "street_number": number,
        "street_name": street,
        "colocator_kind": colocator_kind(colocator),
        "precinct_id": row.get("precinct_id") or "lane-eugene",
    }


def residence_address(row: dict) -> dict:
    addr = {
        "@type": "addr.NumberedThoroughfareAddress_type",
        "CompleteStreetName": row["street_name"],
        "CompletePlaceName1": row.get("city") or "",
        "StateName": row.get("state") or "OR",
        "ZipCode": row.get("zip_code") or "",
    }
    if row.get("street_number"):
        addr["CompleteAddressNumber"] = row["street_number"]
    return addr
