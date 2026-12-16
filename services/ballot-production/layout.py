"""List → standard-grid ballot face at 300 dpi.

Registration does not own candidates. This function consumes an election
definition list (contests, options, party glyphs) and emits geometry plus a PNG.
Chromium is not in this path.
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


def _font(size: int) -> ImageFont.ImageFont:
    for path in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def layout_ballot(spec: dict) -> tuple[dict | None, list[dict]]:
    """Turn a contest list into ZTE.BallotFace geometry.

    spec keys: ballot_style_id, printed_code (U), title, contests[],
    allow_list, party_glyph.
    """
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

    fiducials = [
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
    barcode = {
        "symbology": "qr",
        "payload": printed,
        "x": MARGIN + FIDUCIAL + int(0.15 * DPI),
        "y": MARGIN,
        "width": BARCODE_H,
        "height": BARCODE_H,
    }

    y = MARGIN + BARCODE_H + int(0.2 * DPI)
    regions = []
    labels = []
    title = spec.get("title") or "Ballot"
    labels.append({"kind": "title", "text": title, "x": barcode["x"] + BARCODE_H + 20, "y": MARGIN + 10})
    labels.append({"kind": "u_note", "text": f"U {printed}", "x": barcode["x"] + BARCODE_H + 20, "y": MARGIN + 50})

    for contest in spec.get("contests") or []:
        labels.append(
            {
                "kind": "contest",
                "text": contest.get("name") or contest["id"],
                "x": MARGIN,
                "y": y,
            }
        )
        y += int(0.28 * DPI)
        for opt in contest.get("options") or []:
            if y + ROW_H > HEIGHT - MARGIN - FIDUCIAL:
                return None, [{"code": "overflow", "message": "contest list does not fit one letter page"}]
            oval = {
                "@type": "ZTE.SelectionRegion",
                "ballot_style_id": style_id,
                "contest_id": contest["id"],
                "option_id": opt["id"],
                "x": MARGIN,
                "y": y,
                "width": OVAL_W,
                "height": OVAL_H,
                "unit": "px",
            }
            regions.append(oval)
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
        y += CONTEST_GAP

    face = {
        "@type": "ZTE.BallotFace",
        "ballot_style_id": style_id,
        "dpi": DPI,
        "width": WIDTH,
        "height": HEIGHT,
        "unit": "px",
        "printed_code": printed,
        "fiducials": fiducials,
        "barcode": barcode,
        "selection_regions": regions,
        "labels": labels,
    }
    return face, []


def paint_png(face: dict) -> bytes:
    """Rasterize a BallotFace. Geometry comes from layout_ballot, not CSS."""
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

    buf = BytesIO()
    im.save(buf, format="PNG", dpi=(DPI, DPI))
    return buf.getvalue()
