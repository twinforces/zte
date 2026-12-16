"""PNG → ZTE.WireBallot. Live dual-scan agrees on boxes, not pixels."""

from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw

from layout import HEIGHT, WIDTH, cached_style_page
from orient import canonicalize_png
from qr_read import read_printed_code
from uuidv7 import uuidv4

DEFAULT_FILL = 0.10


def tie_epsilon(threshold: float) -> float:
    return 0.5 * threshold


def _pages(png: bytes) -> list[Image.Image]:
    im = Image.open(BytesIO(png)).convert("L")
    if im.size == (WIDTH, HEIGHT):
        return [im]
    if im.size[0] == WIDTH and im.size[1] % HEIGHT == 0:
        n = im.size[1] // HEIGHT
        return [
            im.crop((0, i * HEIGHT, WIDTH, (i + 1) * HEIGHT)) for i in range(n)
        ]
    raise ValueError("scan is not letter 300 dpi")


def _ellipse_mask(w: int, h: int, inset: int = 6) -> Image.Image:
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).ellipse([inset, inset, w - 1 - inset, h - 1 - inset], fill=255)
    return m


def region_fill(scan: Image.Image, empty: Image.Image, region: dict) -> float:
    """Ink added inside the oval versus the empty style page."""
    x, y, w, h = (
        int(region["x"]),
        int(region["y"]),
        int(region["width"]),
        int(region["height"]),
    )
    box = (x, y, x + w, y + h)
    mask = _ellipse_mask(w, h)
    s = scan.crop(box)
    e = empty.crop(box)
    mask_px = list(mask.getdata())
    scan_px = list(s.getdata())
    empty_px = list(e.getdata())
    area = 0
    ink = 0
    for m, sp, ep in zip(mask_px, scan_px, empty_px):
        if m < 128:
            continue
        area += 1
        if sp < ep - 24:
            ink += 1
        elif sp < 96 and ep >= 160:
            ink += 1
    if area == 0:
        return 0.0
    return ink / area


def interpret_contest(
    fills: list[tuple[str, float]],
    *,
    vote_for: int,
    threshold: float,
) -> dict[str, str]:
    """option_id → mark|no_mark. Vote-for-1 uses most-filled; ties overvote."""
    eps = tie_epsilon(threshold)
    states = {oid: "no_mark" for oid, _ in fills}
    above = [(oid, f) for oid, f in fills if f >= threshold]
    if not above:
        return states
    if vote_for != 1:
        for oid, _ in above:
            states[oid] = "mark"
        return states
    above.sort(key=lambda t: t[1], reverse=True)
    top_id, top = above[0]
    tied = [oid for oid, f in above if (top - f) < eps]
    if len(tied) > 1:
        for oid in tied:
            states[oid] = "mark"
        return states
    states[top_id] = "mark"
    return states


def png_to_wire(
    png: bytes,
    book: dict,
    *,
    printed_code: str | None = None,
    vote_for: dict[str, int] | None = None,
    mark_fill_threshold: float = DEFAULT_FILL,
) -> dict:
    png = canonicalize_png(png, book)
    pages = _pages(png)
    faces = book.get("faces") or []
    if len(pages) != len(faces):
        raise ValueError("page count does not match ballot book")
    vf = dict(vote_for or {})
    marks: list[dict] = []
    fills_by_contest: dict[str, list[tuple[str, float]]] = {}
    for page_im, face in zip(pages, faces):
        empty = cached_style_page(face)
        for r in face.get("selection_regions") or []:
            frac = region_fill(page_im, empty, r)
            cid = r["contest_id"]
            fills_by_contest.setdefault(cid, []).append((r["option_id"], frac))
    for cid, rows in fills_by_contest.items():
        n = int(vf.get(cid) or 1)
        states = interpret_contest(
            rows, vote_for=n, threshold=mark_fill_threshold
        )
        for oid, _ in rows:
            marks.append({"option_id": oid, "state": states[oid]})
    marks.sort(key=lambda m: m["option_id"])
    ballot_id = printed_code or ""
    if not ballot_id:
        ballot_id = read_printed_code(png, book)
    return {
        "@type": "ZTE.WireBallot",
        "id": uuidv4(),
        "ballot_id": ballot_id,
        "marks": marks,
    }


def wires_agree(a: dict, b: dict) -> bool:
    if a.get("ballot_id") != b.get("ballot_id"):
        return False
    ma = {(m["option_id"], m["state"]) for m in a.get("marks") or []}
    mb = {(m["option_id"], m["state"]) for m in b.get("marks") or []}
    return ma == mb
