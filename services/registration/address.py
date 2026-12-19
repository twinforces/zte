"""Canonical addresses, unrounded points, colocator grid. Pattern from 990tools.

NIST VRI keeps the thoroughfare on the voter. Parallel Address rows are uses
of a place: address_type plus master_id (owner of the de-duped string).
Geocoding is a cache keyed by canonical_address. Colocator LL:0.0001° is the
grid string for cheap equality, not the stored coordinate.
"""

from __future__ import annotations

import json
import re
from typing import Any

from uuidv7 import uuidv7

from ledger import utc_now

STREET_FIXES = {
    "ST": "Street",
    "AVE": "Avenue",
    "AV": "Avenue",
    "RD": "Road",
    "BLVD": "Boulevard",
    "LN": "Lane",
    "DR": "Drive",
    "CT": "Court",
    "PL": "Place",
    "HWY": "Highway",
    "PKWY": "Parkway",
    "CIR": "Circle",
}
UNIT_FIXES = {"APT": "Apartment", "STE": "Suite", "UNIT": "Unit", "#": "#"}
PO_BOX_RE = re.compile(r"P\.?\s*O\.?\s*BOX\s*([A-Z0-9-]*)", re.I)
PO_NUM_RE = re.compile(r"^[A-Z0-9-]+$")
ZIP5_RE = re.compile(r"^(\d{5})")
ADDRESS_TYPES = ("residence", "mailing", "previous")


def colocator_key(lat, lon) -> str | None:
    """Round to 0.0001 degrees (~same building). Grid join, not stored truth."""
    try:
        la = float(f"{float(lat):.4f}")
        lo = float(f"{float(lon):.4f}")
    except (TypeError, ValueError):
        return None
    return f"LL:{la:.4f}:{lo:.4f}"


def unrounded(val) -> float | None:
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _expand_last(words: list[str], table: dict[str, str]) -> list[str]:
    if words and words[-1].upper().rstrip(".") in table:
        words = words[:-1] + [table[words[-1].upper().rstrip(".")]]
    return words


def canonicalize_parts(
    line1: str | None,
    line2: str | None,
    city: str | None,
    state: str | None,
    zip_code: str | None,
) -> dict[str, Any]:
    line1 = (line1 or "").strip() or None
    line2 = (line2 or "").strip() or None
    city = (city or "").strip() or None
    state = (state or "").strip().upper() or None
    zip_code = (zip_code or "").strip() or None
    zip4 = None
    if zip_code:
        m = ZIP5_RE.match(zip_code.replace("-", ""))
        if m:
            zip4 = zip_code.replace("-", "")[5:9] or None
            zip_code = m.group(1)
    if line1:
        line1 = " ".join(_expand_last(line1.split(), STREET_FIXES))
    if line2:
        words = line2.split()
        if len(words) >= 2 and words[-2].upper().rstrip(".") in UNIT_FIXES:
            words[-2] = UNIT_FIXES[words[-2].upper().rstrip(".")]
            line2 = " ".join(words)
    po_box = None
    for line in (line1, line2):
        if not line:
            continue
        hit = PO_BOX_RE.search(line)
        if not hit:
            continue
        raw = (hit.group(1) or "").strip()
        if raw and PO_NUM_RE.match(raw):
            po_box = raw
        else:
            po_box = "POBOX"
        break
    if po_box == "POBOX":
        colocator = f"PO:BOX:{zip_code or ''}"
    elif po_box:
        colocator = f"PO:{po_box}:{zip_code or ''}"
    else:
        colocator = None
    parts: list[str] = []
    if po_box:
        parts.append("PO Box" if po_box == "POBOX" else f"PO Box {po_box}")
    if line1 and not (po_box and line1.upper().startswith("P")):
        parts.append(line1)
    elif line1 and not po_box:
        parts.append(line1)
    if line2 and not po_box:
        parts.append(line2)
    if city:
        parts.append(city)
    if state:
        parts.append(state)
    if zip_code:
        parts.append(zip_code)
    canonical = ", ".join(parts).title() if parts else ""
    return {
        "address_line1": line1,
        "address_line2": line2,
        "city": city,
        "state": state,
        "zip_code": zip_code,
        "zip4": zip4,
        "po_box": po_box,
        "canonical_address": canonical,
        "colocator": colocator,
    }


def from_nist_addr(addr: dict | None) -> dict[str, Any]:
    if not isinstance(addr, dict):
        return {}
    number = (addr.get("CompleteAddressNumber") or "").strip()
    street = (addr.get("CompleteStreetName") or "").strip()
    line1 = " ".join(p for p in (number, street) if p) or None
    return canonicalize_parts(
        line1,
        addr.get("CompleteSubaddressIdentifier") or addr.get("address_line2"),
        addr.get("CompletePlaceName1") or addr.get("city"),
        addr.get("StateName") or addr.get("state"),
        addr.get("ZipCode") or addr.get("zip_code"),
    )


def ensure_tables(ledger: Any) -> None:
    ledger.con.execute(
        """
        CREATE TABLE IF NOT EXISTS geocodings (
          id VARCHAR PRIMARY KEY,
          canonical_address VARCHAR NOT NULL,
          normalized_json VARCHAR,
          latitude DOUBLE,
          longitude DOUBLE,
          colocator VARCHAR,
          geocoding_status VARCHAR NOT NULL,
          source VARCHAR,
          created_at VARCHAR NOT NULL
        );
        CREATE TABLE IF NOT EXISTS addresses (
          id VARCHAR PRIMARY KEY,
          master_id VARCHAR,
          owner_id VARCHAR NOT NULL,
          address_type VARCHAR NOT NULL,
          address_line1 VARCHAR,
          address_line2 VARCHAR,
          city VARCHAR,
          state VARCHAR,
          zip_code VARCHAR,
          zip4 VARCHAR,
          po_box VARCHAR,
          canonical_address VARCHAR,
          geocoding_id VARCHAR,
          latitude DOUBLE,
          longitude DOUBLE,
          colocator VARCHAR,
          valid BOOLEAN NOT NULL,
          created_at VARCHAR NOT NULL
        );
        """
    )


def _upsert_geocoding(
    ledger: Any,
    canonical: str,
    lat: float | None,
    lon: float | None,
    colocator: str | None,
    status: str,
    source: str | None,
) -> str:
    row = ledger.con.execute(
        "SELECT id FROM geocodings WHERE canonical_address = ?",
        [canonical],
    ).fetchone()
    if row:
        gid = row[0]
        if lat is not None:
            ledger.con.execute(
                """
                UPDATE geocodings
                SET latitude = ?, longitude = ?, colocator = COALESCE(?, colocator),
                    geocoding_status = ?
                WHERE id = ?
                """,
                [lat, lon, colocator, status, gid],
            )
        return gid
    gid = uuidv7()
    now = utc_now()
    census = json.dumps({"street": canonical, "lat": lat, "lon": lon})
    ledger.con.execute(
        """
        INSERT INTO geocodings (
          id, canonical_address, normalized_json, latitude, longitude,
          colocator, geocoding_status, source, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [gid, canonical, census, lat, lon, colocator, status, source, now],
    )
    ledger.append_fact(
        "ZTE.Geocoding",
        {
            "@type": "ZTE.Geocoding",
            "id": gid,
            "canonical_address": canonical,
            "latitude": lat,
            "longitude": lon,
            "colocator": colocator,
            "geocoding_status": status,
            "source": source,
        },
    )
    return gid


def _master_id(ledger: Any, canonical: str, new_id: str) -> str:
    row = ledger.con.execute(
        """
        SELECT COALESCE(master_id, id) FROM addresses
        WHERE canonical_address = ? AND valid = TRUE
        ORDER BY created_at, id LIMIT 1
        """,
        [canonical],
    ).fetchone()
    if row and row[0]:
        return row[0]
    return new_id


def record_address(
    ledger: Any,
    owner_id: str,
    address_type: str,
    parts: dict[str, Any],
    lat: float | None,
    lon: float | None,
    geocode_status: str,
    source: str | None,
) -> str | None:
    ensure_tables(ledger)
    canonical = parts.get("canonical_address") or ""
    if not canonical and lat is None:
        return None
    grid = parts.get("colocator") or colocator_key(lat, lon)
    status = geocode_status or ("ok" if lat is not None else "pending")
    gid = _upsert_geocoding(ledger, canonical or grid or owner_id, lat, lon, grid, status, source)
    aid = uuidv7()
    mid = _master_id(ledger, canonical, aid)
    now = utc_now()
    body = {
        "@type": "ZTE.Address",
        "id": aid,
        "master_id": mid,
        "owner_id": owner_id,
        "address_type": address_type,
        "canonical_address": canonical,
        "geocoding_id": gid,
        "latitude": lat,
        "longitude": lon,
        "colocator": grid,
        **{k: parts.get(k) for k in (
            "address_line1",
            "address_line2",
            "city",
            "state",
            "zip_code",
            "zip4",
            "po_box",
        )},
    }
    ledger.con.execute(
        """
        INSERT INTO addresses (
          id, master_id, owner_id, address_type, address_line1, address_line2,
          city, state, zip_code, zip4, po_box, canonical_address, geocoding_id,
          latitude, longitude, colocator, valid, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, ?)
        """,
        [
            aid,
            mid,
            owner_id,
            address_type,
            parts.get("address_line1"),
            parts.get("address_line2"),
            parts.get("city"),
            parts.get("state"),
            parts.get("zip_code"),
            parts.get("zip4"),
            parts.get("po_box"),
            canonical,
            gid,
            lat,
            lon,
            grid,
            now,
        ],
    )
    ledger.append_fact("ZTE.Address", body)
    return aid


def persist_from_register(ledger: Any, voter_id: str, body: dict) -> None:
    voter = body.get("Voter") if isinstance(body.get("Voter"), dict) else {}
    latlng = body.get("LatLng") if isinstance(body.get("LatLng"), dict) else {}
    lat = unrounded(body.get("latitude"))
    lon = unrounded(body.get("longitude"))
    if lat is None:
        lat = unrounded(latlng.get("Latitude"))
    if lon is None:
        lon = unrounded(latlng.get("Longitude"))
    res = voter.get("ResidenceAddress") if isinstance(voter.get("ResidenceAddress"), dict) else {}
    if lat is None:
        lat = unrounded(res.get("AddressLatitude"))
    if lon is None:
        lon = unrounded(res.get("AddressLongitude"))
    status = body.get("geocode_status") or ("ok" if lat is not None else "pending")
    source = body.get("geocode_source") or (latlng.get("Source") if latlng else None) or "clerk"
    if res:
        record_address(
            ledger,
            voter_id,
            "residence",
            from_nist_addr(res),
            lat,
            lon,
            status,
            source,
        )
    mailing = voter.get("MailingAddress") if isinstance(voter.get("MailingAddress"), dict) else {}
    if mailing and not voter.get("ResidenceAddressIsMailingAddress"):
        record_address(
            ledger,
            voter_id,
            "mailing",
            from_nist_addr(mailing),
            unrounded(mailing.get("AddressLatitude")),
            unrounded(mailing.get("AddressLongitude")),
            "pending",
            source,
        )
    previous = (
        voter.get("PreviousResidenceAddress")
        if isinstance(voter.get("PreviousResidenceAddress"), dict)
        else {}
    )
    if previous:
        record_address(
            ledger,
            voter_id,
            "previous",
            from_nist_addr(previous),
            unrounded(previous.get("AddressLatitude")),
            unrounded(previous.get("AddressLongitude")),
            "pending",
            source,
        )


def list_for_owner(ledger: Any, owner_id: str) -> list[dict]:
    ensure_tables(ledger)
    rows = ledger.con.execute(
        """
        SELECT id, master_id, owner_id, address_type, address_line1, city, state,
               zip_code, canonical_address, geocoding_id, latitude, longitude,
               colocator, valid, created_at
        FROM addresses WHERE owner_id = ? ORDER BY created_at, id
        """,
        [owner_id],
    ).fetchall()
    keys = (
        "id",
        "master_id",
        "owner_id",
        "address_type",
        "address_line1",
        "city",
        "state",
        "zip_code",
        "canonical_address",
        "geocoding_id",
        "latitude",
        "longitude",
        "colocator",
        "valid",
        "created_at",
    )
    return [dict(zip(keys, r, strict=True)) for r in rows]


def uses_for(ledger: Any, key: str) -> list[dict]:
    """id may be owner, address id, colocator, or canonical string."""
    ensure_tables(ledger)
    by_owner = list_for_owner(ledger, key)
    if by_owner:
        return by_owner
    rows = ledger.con.execute(
        """
        SELECT id, master_id, owner_id, address_type, address_line1, city, state,
               zip_code, canonical_address, geocoding_id, latitude, longitude,
               colocator, valid, created_at
        FROM addresses
        WHERE id = ? OR master_id = ? OR colocator = ? OR canonical_address = ?
        ORDER BY created_at, id
        """,
        [key, key, key, key],
    ).fetchall()
    keys = (
        "id",
        "master_id",
        "owner_id",
        "address_type",
        "address_line1",
        "city",
        "state",
        "zip_code",
        "canonical_address",
        "geocoding_id",
        "latitude",
        "longitude",
        "colocator",
        "valid",
        "created_at",
    )
    return [dict(zip(keys, r, strict=True)) for r in rows]
