"""List → standard-grid ballot faces at 300 dpi.

Registration does not own candidates. This function consumes an election
definition list (contests, options, party glyphs) and emits geometry plus PNGs.
Chromium is not in this path.

Pagination is the layout, not an overflow exception: pack as many races as
will fit on a letter sheet (paper is expensive), then continue. A contest
that will not fit the remaining space starts a new page. A contest taller
than one content area continues on the next sheet.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST, sequence_errors
from PIL import Image, ImageDraw, ImageFont
import segno

DPI = 300
LETTER_IN = (8.5, 11)
WIDTH = int(LETTER_IN[0] * DPI)
HEIGHT = int(LETTER_IN[1] * DPI)
MARGIN = int(0.5 * DPI)
FIDUCIAL = int(0.3 * DPI)
OVAL_W = int(0.28 * DPI)
OVAL_H = int(0.18 * DPI)
ROW_H = int(0.42 * DPI)
CONTEST_GAP = int(0.22 * DPI)
BARCODE_H = int(0.7 * DPI)
HEADER_H = int(0.28 * DPI)
CONTENT_TOP = MARGIN + BARCODE_H + int(0.2 * DPI)
CONTENT_BOTTOM = HEIGHT - MARGIN - FIDUCIAL
USABLE = CONTENT_BOTTOM - CONTENT_TOP


def _font(size: int) -> ImageFont.ImageFont:
    for path in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _fiducials() -> list[dict]:
    return [
        {
            "shape": "square",
            "corner": "ul",
            "x": MARGIN,
            "y": MARGIN,
            "width": FIDUCIAL,
            "height": FIDUCIAL,
        },
        {
            "shape": "circle",
            "corner": "lr",
            "x": WIDTH - MARGIN - FIDUCIAL,
            "y": HEIGHT - MARGIN - FIDUCIAL,
            "width": FIDUCIAL,
            "height": FIDUCIAL,
        },
    ]


def _pack_pages(contests: list[dict]) -> list[list[dict]]:
    """Greedy pack: as many whole races as fit, then the next sheet.

    Chunk: contest, options (maybe a slice), continued (True if split).
    """
    pages: list[list[dict]] = []
    current: list[dict] = []
    used = 0

    def flush() -> None:
        nonlocal current, used
        if current:
            pages.append(current)
        current = []
        used = 0

    def space_left() -> int:
        gap = CONTEST_GAP if current else 0
        return USABLE - used - gap

    for contest in contests:
        remaining = list(contest.get("options") or [])
        continued = False
        while True:
            sl = space_left()
            if not remaining:
                if sl >= HEADER_H:
                    gap = CONTEST_GAP if current else 0
                    current.append(
                        {"contest": contest, "options": [], "continued": continued}
                    )
                    used += gap + HEADER_H
                    break
                if current:
                    flush()
                    continue
                break
            max_opts = (sl - HEADER_H) // ROW_H
            if max_opts < 1:
                if current:
                    flush()
                    continue
                max_opts = max(1, (USABLE - HEADER_H) // ROW_H)
            take = min(len(remaining), int(max_opts))
            chunk_opts = remaining[:take]
            remaining = remaining[take:]
            gap = CONTEST_GAP if current else 0
            h = HEADER_H + take * ROW_H
            current.append(
                {
                    "contest": contest,
                    "options": chunk_opts,
                    "continued": continued,
                }
            )
            used += gap + h
            continued = True
            if remaining:
                flush()
                continue
            break
    if current:
        pages.append(current)
    if not pages:
        pages.append([])
    return pages


def _paint_chunks(
    chunks: list[dict],
    style_id: str,
    printed: str,
    page: int,
    page_count: int,
    title: str,
) -> dict:
    barcode = {
        "symbology": "qr",
        "payload": f"{printed}/p{page}",
        "x": MARGIN + FIDUCIAL + int(0.15 * DPI),
        "y": MARGIN,
        "width": BARCODE_H,
        "height": BARCODE_H,
    }
    y = CONTENT_TOP
    regions = []
    labels = [
        {
            "kind": "title",
            "text": f"{title} · p. {page} / {page_count}",
            "x": barcode["x"] + BARCODE_H + 20,
            "y": MARGIN + 10,
        },
        {
            "kind": "u_note",
            "text": f"U {printed}",
            "x": barcode["x"] + BARCODE_H + 20,
            "y": MARGIN + 50,
        },
    ]
    for i, chunk in enumerate(chunks):
        if i:
            y += CONTEST_GAP
        contest = chunk["contest"]
        name = contest.get("name") or contest["id"]
        if chunk["continued"]:
            name = f"{name} (cont.)"
        labels.append({"kind": "contest", "text": name, "x": MARGIN, "y": y})
        y += HEADER_H
        for opt in chunk["options"]:
            regions.append(
                {
                    "@type": "ZTE.SelectionRegion",
                    "ballot_style_id": style_id,
                    "contest_id": contest["id"],
                    "option_id": opt["id"],
                    "page": page,
                    "x": MARGIN,
                    "y": y,
                    "width": OVAL_W,
                    "height": OVAL_H,
                    "unit": "px",
                }
            )
            seq = "".join(opt.get("sequence") or [])
            labels.append(
                {
                    "kind": "option",
                    "option_id": opt["id"],
                    "text": f"{opt.get('name') or opt['id']}  {seq}",
                    "x": MARGIN + OVAL_W + 18,
                    "y": y,
                }
            )
            y += ROW_H
    return {
        "@type": "ZTE.BallotFace",
        "ballot_style_id": style_id,
        "page": page,
        "page_count": page_count,
        "dpi": DPI,
        "width": WIDTH,
        "height": HEIGHT,
        "unit": "px",
        "printed_code": printed,
        "fiducials": _fiducials(),
        "barcode": barcode,
        "selection_regions": regions,
        "labels": labels,
    }


def layout_ballot(spec: dict) -> tuple[dict | None, list[dict]]:
    """Turn a contest list into a ZTE.BallotBook (one or more letter faces)."""
    allow = spec.get("allow_list") or SLOPPY_EXAMPLE_ALLOW_LIST
    party_glyph = spec.get("party_glyph") or {}
    rows = []
    for contest in spec.get("contests") or []:
        for opt in contest.get("options") or []:
            rows.append(
                {
                    "candidate_id": opt["id"],
                    "party_id": opt.get("party_id"),
                    "sequence": opt.get("sequence") or [],
                }
            )
    errors = sequence_errors(rows, allow, party_glyph=party_glyph)
    if errors:
        return None, errors

    style_id = spec.get("ballot_style_id") or "style-1"
    printed = spec.get("printed_code") or ""
    if not printed:
        return None, [{"code": "missing_u", "message": "printed_code (U) required"}]

    packed = _pack_pages(list(spec.get("contests") or []))
    page_count = len(packed)
    title = spec.get("title") or "Ballot"
    faces = [
        _paint_chunks(chunks, style_id, printed, i + 1, page_count, title)
        for i, chunks in enumerate(packed)
    ]
    book = {
        "@type": "ZTE.BallotBook",
        "ballot_style_id": style_id,
        "printed_code": printed,
        "page_count": page_count,
        "faces": faces,
    }
    return book, []


def _render_face(face: dict) -> Image.Image:
    im = Image.new("L", (face["width"], face["height"]), 255)
    d = ImageDraw.Draw(im)
    title_font = _font(48)
    body_font = _font(36)
    small_font = _font(28)

    for f in face["fiducials"]:
        box = [f["x"], f["y"], f["x"] + f["width"], f["y"] + f["height"]]
        if f["shape"] == "square":
            d.rectangle(box, fill=0)
        else:
            d.ellipse(box, fill=0)

    qr = segno.make(face["barcode"]["payload"], error="m")
    qr_buf = BytesIO()
    qr.save(qr_buf, kind="png", scale=6, border=2)
    qr_buf.seek(0)
    qr_im = Image.open(qr_buf).convert("L").resize(
        (face["barcode"]["width"], face["barcode"]["height"]),
        Image.Resampling.NEAREST,
    )
    im.paste(qr_im, (face["barcode"]["x"], face["barcode"]["y"]))

    for lab in face["labels"]:
        font = title_font if lab["kind"] == "title" else body_font
        if lab["kind"] == "u_note":
            font = small_font
        d.text((lab["x"], lab["y"]), lab["text"], fill=0, font=font)

    for r in face["selection_regions"]:
        box = [r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]]
        d.ellipse(box, outline=0, width=4)
    return im


def paint_png(face: dict) -> bytes:
    """Rasterize one BallotFace. Geometry comes from layout_ballot, not CSS."""
    buf = BytesIO()
    _render_face(face).save(buf, format="PNG", dpi=(DPI, DPI))
    return buf.getvalue()


def paint_book_png(book: dict) -> bytes:
    """Stack every face in reading order for the clerk preview."""
    faces = book.get("faces") or []
    if not faces:
        return paint_png(
            {
                "@type": "ZTE.BallotFace",
                "width": WIDTH,
                "height": HEIGHT,
                "fiducials": _fiducials(),
                "barcode": {
                    "payload": "empty",
                    "x": MARGIN,
                    "y": MARGIN,
                    "width": BARCODE_H,
                    "height": BARCODE_H,
                },
                "labels": [],
                "selection_regions": [],
            }
        )
    rasters = [_render_face(f) for f in faces]
    out = Image.new("L", (WIDTH, HEIGHT * len(rasters)), 255)
    y = 0
    for im in rasters:
        out.paste(im, (0, y))
        y += HEIGHT
    buf = BytesIO()
    out.save(buf, format="PNG", dpi=(DPI, DPI))
    return buf.getvalue()
