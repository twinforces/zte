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


def is_marginal(fill: float, threshold: float, band: float = 0.05) -> bool:
    """Near the mark/no-mark knob, not empty and not packed."""
    frac = float(fill)
    if frac <= 0 or frac >= 1:
        return False
    return abs(frac - float(threshold)) <= float(band)


def marginal_mark_queue(reviews: dict, *, band: float = 0.05) -> dict:
    sheets = []
    for key in sorted(reviews):
        rec = reviews[key]
        threshold = float(rec.get("mark_fill_threshold") or 0.10)
        fills = rec.get("fills") or {}
        ovals = []
        for oid, frac in fills.items():
            if is_marginal(frac, threshold, band):
                ovals.append(
                    {
                        "option_id": oid,
                        "fill": float(frac),
                        "threshold": threshold,
                    }
                )
        if not ovals:
            continue
        sheets.append(
            {
                "@type": "ZTE.MarginalMarkSheet",
                "printed_code": rec.get("printed_code") or key,
                "oriented_png_sha256": rec.get("oriented_png_sha256"),
                "ovals": ovals,
                "status": rec.get("status") or "open",
            }
        )
    return {
        "@type": "ZTE.MarginalMarkQueue",
        "sheets": sheets,
        "sheet_count": len(sheets),
    }


def marks_from_fills(fills: dict[str, float], threshold: float) -> dict[str, str]:
    return {
        oid: ("mark" if float(frac) >= threshold else "no_mark")
        for oid, frac in fills.items()
    }


def store_oriented(store, png: bytes, book: dict | None) -> str:
    return store.put(canonicalize_png(png, book))


def original_marks_from_wire(wire: dict | None) -> list[dict]:
    rows: list[dict] = []
    if not isinstance(wire, dict):
        return rows
    for m in wire.get("marks") or []:
        oid = str((m or {}).get("option_id") or "").strip()
        state = str((m or {}).get("state") or "").strip()
        if oid and state in {"mark", "no_mark"}:
            rows.append({"option_id": oid, "state": state})
    return rows


def marks_fp(marks: list | None) -> tuple:
    return tuple(
        sorted(
            (
                str(m.get("option_id") or ""),
                str(m.get("state") or ""),
            )
            for m in (marks or [])
            if isinstance(m, dict)
        )
    )


def changed_bits(original: list | None, current: list | None) -> list[dict]:
    orig = {
        str(m.get("option_id")): str(m.get("state"))
        for m in (original or [])
        if isinstance(m, dict) and m.get("option_id")
    }
    out: list[dict] = []
    for m in current or []:
        if not isinstance(m, dict):
            continue
        oid = str(m.get("option_id") or "")
        state = str(m.get("state") or "")
        prev = orig.get(oid)
        if oid and prev and prev != state:
            out.append({"option_id": oid, "from": prev, "to": state})
    return out


def empty_review(
    *,
    printed_code: str,
    oriented_png_sha256: str,
    camera_png_sha256: str,
    options: list[dict],
    fills: dict[str, float] | None = None,
    mark_fill_threshold: float = 0.10,
    original_marks: list[dict] | None = None,
) -> dict:
    return {
        "@type": "ZTE.BallotReview",
        "printed_code": printed_code,
        "oriented_png_sha256": oriented_png_sha256,
        "camera_png_sha256": camera_png_sha256,
        "options": options,
        "fills": fills or {},
        "mark_fill_threshold": mark_fill_threshold,
        "original_marks": list(original_marks or []),
        "interpretations": [],
        "contacts": [],
        "status": "open",
        "changed_bits": [],
        "disagreement": None,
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
        "changed_bits": changed_bits(review.get("original_marks"), cleaned),
    }
    others = [
        r
        for r in (review.get("interpretations") or [])
        if r.get("actor_key_id") != actor
    ]
    proposed = others + [row]
    parties = {str(r.get("party_id") or "") for r in proposed}
    if len(proposed) >= 2 and len(parties) < 2:
        raise ValueError("same_party|two-party boards need different party_id")
    review["interpretations"] = proposed
    original = review.get("original_marks") or []
    if len(proposed) < 2:
        review["status"] = "open"
        review["changed_bits"] = changed_bits(original, cleaned)
        review["disagreement"] = None
        return review
    fps = {marks_fp(r.get("marks")) for r in proposed}
    if len(fps) == 1:
        review["status"] = "agreed"
        review["changed_bits"] = changed_bits(original, proposed[0].get("marks"))
        review["disagreement"] = None
        return review
    stamp = rec.get("recorded_at")
    review["status"] = "disagreed"
    review["changed_bits"] = []
    review["disagreement"] = {
        "@type": "ZTE.AdjudicationDisagreement",
        "printed_code": review.get("printed_code"),
        "actor_ids": [r.get("actor_key_id") for r in proposed],
        "party_ids": [r.get("party_id") for r in proposed],
        "summary": "two-party occupancy split; no silent majority; paper stays",
        "detected_at": stamp,
    }
    return review


def adjudication_entry(review: dict) -> dict:
    """Public log row. Original occupancy vs readers. Paper / camera PNG stay."""
    original = list(review.get("original_marks") or [])
    readers = []
    for r in review.get("interpretations") or []:
        readers.append(
            {
                "actor_key_id": r.get("actor_key_id"),
                "party_id": r.get("party_id"),
                "marks": r.get("marks") or [],
                "changed_bits": r.get("changed_bits")
                or changed_bits(original, r.get("marks")),
                "recorded_at": r.get("recorded_at"),
            }
        )
    return {
        "@type": "ZTE.AdjudicationLogEntry",
        "printed_code": review.get("printed_code"),
        "original_marks": original,
        "interpretations": readers,
        "changed_bits": review.get("changed_bits") or [],
        "status": review.get("status") or "open",
        "disagreement": review.get("disagreement"),
    }


def adjudication_log(reviews: dict, *, printed_code: str | None = None) -> dict:
    rows = []
    for key in sorted(reviews):
        if printed_code and key != printed_code:
            continue
        rec = reviews[key]
        if not rec.get("interpretations"):
            continue
        rows.append(adjudication_entry(rec))
    return {
        "@type": "ZTE.AdjudicationLog",
        "entries": rows,
        "sheet_count": len(rows),
    }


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
