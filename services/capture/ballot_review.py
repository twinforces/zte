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
from wire_read import interpret_contest, region_fill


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


STATION_CLASSES = ("overvote", "undervote", "unreadable", "non-vote")


def vote_variation_map(book: dict | None, override: dict | None = None) -> dict[str, str]:
    """Contest id → NIST VoteVariation. Oval fill is n-of-m unless the book says rcv."""
    vv: dict[str, str] = {}
    for face in (book or {}).get("faces") or []:
        for box in face.get("contest_boxes") or []:
            cid = str(box.get("contest_id") or "").strip()
            if cid:
                vv.setdefault(cid, str(box.get("VoteVariation") or "n-of-m"))
        for region in face.get("selection_regions") or []:
            cid = str(region.get("contest_id") or "").strip()
            if cid:
                vv.setdefault(cid, "n-of-m")
    for cid, kind in (override or {}).items():
        key = str(cid or "").strip()
        if key:
            vv[key] = str(kind or "n-of-m")
    return vv


def vote_for_map(book: dict | None, override: dict | None = None) -> dict[str, int]:
    vf: dict[str, int] = {}
    for face in (book or {}).get("faces") or []:
        for region in face.get("selection_regions") or []:
            cid = str(region.get("contest_id") or "").strip()
            if cid:
                vf.setdefault(cid, 1)
        for box in face.get("contest_boxes") or []:
            cid = str(box.get("contest_id") or "").strip()
            if cid:
                vf.setdefault(cid, 1)
    for cid, n in (override or {}).items():
        key = str(cid or "").strip()
        if key:
            vf[key] = int(n)
    return vf


def classify_contests(
    fills: dict,
    options: list | None,
    vote_for: dict | None,
    threshold: float,
    *,
    band: float = 0.05,
    vote_variation: dict | None = None,
) -> list[dict]:
    """Contest classes for the mark station. Non-vote = a mark that lost.

    Ranked-choice contests are unreadable from oval fill. Occupancy is not RCTab.
    """
    fills = {str(k): float(v) for k, v in (fills or {}).items()}
    by_contest: dict[str, list[str]] = {}
    for opt in options or []:
        oid = str((opt or {}).get("option_id") or "").strip()
        if not oid:
            continue
        cid = str((opt or {}).get("contest_id") or "").strip() or "_"
        by_contest.setdefault(cid, [])
        if oid not in by_contest[cid]:
            by_contest[cid].append(oid)
    for oid in fills:
        if any(oid in oids for oids in by_contest.values()):
            continue
        by_contest.setdefault("_", []).append(oid)
    vf = {str(k): int(v) for k, v in (vote_for or {}).items()}
    variations = {str(k): str(v) for k, v in (vote_variation or {}).items()}
    contests = []
    for cid in sorted(by_contest):
        oids = by_contest[cid]
        n = int(vf.get(cid) or 1)
        pairs = [(oid, float(fills.get(oid) or 0.0)) for oid in oids]
        ranked = variations.get(cid) == "rcv"
        states = (
            {oid: "no_mark" for oid, _ in pairs}
            if ranked
            else interpret_contest(pairs, vote_for=n, threshold=threshold)
        )
        n_mark = sum(1 for s in states.values() if s == "mark")
        unread = [oid for oid, frac in pairs if is_marginal(frac, threshold, band)]
        if ranked or unread:
            contest_class = "unreadable"
        elif n_mark > n:
            contest_class = "overvote"
        elif n_mark < n:
            contest_class = "undervote"
        else:
            contest_class = "ok"
        ovals = []
        for oid, frac in pairs:
            if ranked or is_marginal(frac, threshold, band):
                oval_class = "unreadable"
            elif states.get(oid) == "mark":
                oval_class = "overvote" if contest_class == "overvote" else "vote"
            elif frac >= float(threshold):
                oval_class = "non-vote"
            elif frac > 0:
                oval_class = "undervote"
            else:
                oval_class = "empty"
            ovals.append(
                {
                    "option_id": oid,
                    "contest_id": cid if cid != "_" else None,
                    "fill": round(frac, 4),
                    "threshold": float(threshold),
                    "class": oval_class,
                }
            )
        contests.append(
            {
                "contest_id": None if cid == "_" else cid,
                "vote_for": n,
                "class": contest_class,
                "mark_count": n_mark,
                "ovals": ovals,
            }
        )
    return contests


def station_classes(contests: list) -> list[str]:
    found: set[str] = set()
    for contest in contests or []:
        cls = str(contest.get("class") or "")
        ovals = contest.get("ovals") or []
        if cls == "overvote":
            found.add("overvote")
        if cls == "unreadable":
            found.add("unreadable")
        if cls == "undervote" and any(float(o.get("fill") or 0) > 0 for o in ovals):
            found.add("undervote")
        if any(o.get("class") == "non-vote" for o in ovals):
            found.add("non-vote")
    return [c for c in STATION_CLASSES if c in found]


def class_counts(sheets: list) -> dict[str, int]:
    counts = {c: 0 for c in STATION_CLASSES}
    for sheet in sheets:
        for cls in sheet.get("classes") or []:
            if cls in counts:
                counts[cls] += 1
    return counts


def marginal_mark_queue(reviews: dict, *, band: float = 0.05) -> dict:
    """Sheets that need the two-party mark station, not only the fill knob."""
    sheets = []
    for key in sorted(reviews):
        rec = reviews[key]
        threshold = float(rec.get("mark_fill_threshold") or 0.10)
        fills = rec.get("fills") or {}
        contests = classify_contests(
            fills,
            rec.get("options") or [],
            rec.get("vote_for") or {},
            threshold,
            band=band,
            vote_variation=rec.get("vote_variation") or {},
        )
        classes = station_classes(contests)
        ovals = []
        for contest in contests:
            for oval in contest.get("ovals") or []:
                if oval.get("class") == "unreadable":
                    ovals.append(oval)
        if not classes:
            continue
        sheets.append(
            {
                "@type": "ZTE.MarginalMarkSheet",
                "printed_code": rec.get("printed_code") or key,
                "oriented_png_sha256": rec.get("oriented_png_sha256"),
                "options": rec.get("options") or [],
                "fills": fills,
                "mark_fill_threshold": threshold,
                "vote_for": rec.get("vote_for") or {},
                "ovals": ovals,
                "contests": contests,
                "classes": classes,
                "status": rec.get("status") or "open",
                "interpretations": rec.get("interpretations") or [],
                "disagreement": rec.get("disagreement"),
            }
        )
    return {
        "@type": "ZTE.MarginalMarkQueue",
        "sheets": sheets,
        "sheet_count": len(sheets),
        "class_counts": class_counts(sheets),
    }


def close_contest_gallery(
    reviews: dict, *, contest_id: str | None = None, band: float = 0.05
) -> dict:
    """Every oval in one contest, including non-votes. Filter by contest_id."""
    wanted = str(contest_id or "").strip()
    contests_seen: dict[str, int] = {}
    ovals = []
    for key in sorted(reviews):
        rec = reviews[key]
        threshold = float(rec.get("mark_fill_threshold") or 0.10)
        classified = classify_contests(
            rec.get("fills") or {},
            rec.get("options") or [],
            rec.get("vote_for") or {},
            threshold,
            band=band,
            vote_variation=rec.get("vote_variation") or {},
        )
        for contest in classified:
            cid = str(contest.get("contest_id") or "").strip()
            if not cid:
                continue
            contests_seen[cid] = int(contest.get("vote_for") or 1)
            if wanted and cid != wanted:
                continue
            for oval in contest.get("ovals") or []:
                ovals.append(
                    {
                        "printed_code": rec.get("printed_code") or key,
                        "oriented_png_sha256": rec.get("oriented_png_sha256"),
                        "contest_id": cid,
                        "option_id": oval.get("option_id"),
                        "fill": oval.get("fill"),
                        "class": oval.get("class"),
                        "threshold": oval.get("threshold"),
                    }
                )
    return {
        "@type": "ZTE.CloseContestGallery",
        "contest_id": wanted or None,
        "vote_for": contests_seen.get(wanted) if wanted else None,
        "contests": sorted(contests_seen),
        "ovals": ovals,
        "oval_count": len(ovals),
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
    vote_for: dict | None = None,
    vote_variation: dict | None = None,
) -> dict:
    return {
        "@type": "ZTE.BallotReview",
        "printed_code": printed_code,
        "oriented_png_sha256": oriented_png_sha256,
        "camera_png_sha256": camera_png_sha256,
        "options": options,
        "fills": fills or {},
        "mark_fill_threshold": mark_fill_threshold,
        "vote_for": dict(vote_for or {}),
        "vote_variation": dict(vote_variation or {}),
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
