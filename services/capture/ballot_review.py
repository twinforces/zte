"""Human ballot interpretation after cameras succeed.

Scanners persist images. Occupancy counters are what fail to commit.
This desk shows the sheet right-way-up (`canonicalize_png`) and lets each
reviewer record their own marks. Staff may contact the voter. Interpretations
are independent; there is no silent average.
"""

from __future__ import annotations

from io import BytesIO

from PIL import Image

from layout import HEIGHT, cached_style_page
from orient import canonicalize_png
from wire_read import region_fill


def option_rows(book: dict) -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    for face in book.get("faces") or []:
        for region in face.get("selection_regions") or []:
            oid = str(region.get("option_id") or "").strip()
            if not oid or oid in seen:
                continue
            seen.add(oid)
            rows.append(
                {
                    "option_id": oid,
                    "contest_id": region.get("contest_id"),
                }
            )
    return rows


def option_fills(png: bytes, book: dict) -> dict[str, float]:
    canon = canonicalize_png(png, book)
    im = Image.open(BytesIO(canon)).convert("L")
    fills: dict[str, float] = {}
    for face in book.get("faces") or []:
        page = int(face.get("page") or 1)
        y_off = (page - 1) * HEIGHT
        empty = cached_style_page(face)
        page_im = (
            im.crop((0, y_off, im.size[0], y_off + HEIGHT))
            if im.size[1] > HEIGHT
            else im
        )
        for region in face.get("selection_regions") or []:
            oid = str(region.get("option_id") or "").strip()
            if not oid:
                continue
            fills[oid] = round(region_fill(page_im, empty, region), 4)
    return fills


def marks_from_fills(fills: dict[str, float], threshold: float) -> dict[str, str]:
    return {
        oid: ("mark" if float(frac) >= threshold else "no_mark")
        for oid, frac in fills.items()
    }


def store_oriented(store, png: bytes, book: dict | None) -> str:
    return store.put(canonicalize_png(png, book))


def empty_review(
    *,
    printed_code: str,
    oriented_png_sha256: str,
    camera_png_sha256: str,
    options: list[dict],
    fills: dict[str, float] | None = None,
    mark_fill_threshold: float = 0.10,
) -> dict:
    return {
        "@type": "ZTE.BallotReview",
        "printed_code": printed_code,
        "oriented_png_sha256": oriented_png_sha256,
        "camera_png_sha256": camera_png_sha256,
        "options": options,
        "fills": fills or {},
        "mark_fill_threshold": mark_fill_threshold,
        "interpretations": [],
        "contacts": [],
    }


def apply_interpretation(review: dict, rec: dict) -> dict:
    actor = str(rec.get("actor_key_id") or "").strip()
    if not actor:
        raise ValueError("missing_actor|meta.actor_key_id required")
    party = str(rec.get("party_id") or "").strip()
    if not party:
        raise ValueError("missing_party|body.party_id required (reviewer affiliation)")
    marks = rec.get("marks")
    if not isinstance(marks, list) or not marks:
        raise ValueError("missing_marks|body.marks is the reviewer's occupancy")
    cleaned = []
    for m in marks:
        oid = str((m or {}).get("option_id") or "").strip()
        state = str((m or {}).get("state") or "").strip()
        if not oid or state not in {"mark", "no_mark"}:
            raise ValueError("bad_marks|each mark is option_id plus mark or no_mark")
        cleaned.append({"option_id": oid, "state": state})
    row = {
        "actor_key_id": actor,
        "party_id": party,
        "marks": cleaned,
        "recorded_at": rec.get("recorded_at"),
    }
    others = [
        r
        for r in (review.get("interpretations") or [])
        if r.get("actor_key_id") != actor
    ]
    review["interpretations"] = others + [row]
    return review


def record_contact(review: dict, rec: dict) -> dict:
    actor = str(rec.get("actor_key_id") or "").strip()
    if not actor:
        raise ValueError("missing_actor|meta.actor_key_id required")
    row = {
        "actor_key_id": actor,
        "note": str(rec.get("note") or "").strip() or "contact voter about this sheet",
        "recorded_at": rec.get("recorded_at"),
    }
    contacts = list(review.get("contacts") or [])
    contacts.append(row)
    review["contacts"] = contacts
    return review
