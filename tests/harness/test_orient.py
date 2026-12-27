"""Wrong-way platen scans rotate onto the published grid."""

from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import HEIGHT, WIDTH, layout_ballot, paint_book_png
from orient import (
    canonicalize_image,
    canonicalize_png,
    fiducial_ccw,
    fiducial_centers,
    published_fiducial_centers,
    to_letter,
)
from qr_read import read_printed_code
from wire_read import png_to_wire


def _book_png(marked: set[str] | None = None) -> tuple[dict, bytes]:
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
        "title": "Kitchen Table 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "vote_for": 1,
                "options": [
                    {
                        "id": "dan",
                        "name": "Dan Sullivan",
                        "party_id": "a",
                        "sequence": ["🐴", "🍎"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada Lovelace",
                        "party_id": "a",
                        "sequence": ["🐴", "⚽"],
                    },
                ],
            }
        ],
    }
    book, errors = layout_ballot(spec)
    assert errors == []
    return book, paint_book_png(book, marked)


def _rotate_png(png: bytes, op) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    buf = BytesIO()
    im.transpose(op).save(buf, format="PNG")
    return buf.getvalue()


def test_upright_needs_no_rotation() -> None:
    _book, png = _book_png()
    im = to_letter(Image.open(BytesIO(png)))
    assert fiducial_ccw(im) == 0
    assert canonicalize_png(png)[:8] == b"\x89PNG\r\n\x1a\n"


def test_upside_down_scan_still_names_u_and_marks() -> None:
    book, png = _book_png({"dan"})
    flipped = _rotate_png(png, Image.ROTATE_180)
    assert flipped != png
    canon = canonicalize_png(flipped)
    assert read_printed_code(canon, book) == book["printed_code"]
    wire = png_to_wire(canon, book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["dan"] == "mark"
    assert states["ada"] == "no_mark"


def test_ninety_degree_scan() -> None:
    book, png = _book_png({"ada"})
    turned = _rotate_png(png, Image.ROTATE_90)
    canon = canonicalize_png(turned)
    im = Image.open(BytesIO(canon))
    assert im.size == (WIDTH, HEIGHT)
    wire = png_to_wire(canon, book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["ada"] == "mark"


def test_aligned_fiducials_stay_put() -> None:
    _book, png = _book_png()
    im = Image.open(BytesIO(canonicalize_png(png))).convert("L")
    got = fiducial_centers(im)
    want = published_fiducial_centers()
    assert got is not None
    for (gx, gy), (wx, wy) in zip(got, want):
        assert abs(gx - wx) <= 2
        assert abs(gy - wy) <= 2


def test_shifted_scan_still_marks() -> None:
    book, png = _book_png({"dan"})
    im = Image.open(BytesIO(png)).convert("L")
    shifted = Image.new("L", (WIDTH, HEIGHT), 255)
    shifted.paste(im, (48, 36))
    buf = BytesIO()
    shifted.save(buf, format="PNG")
    wire = png_to_wire(buf.getvalue(), book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["dan"] == "mark"
    assert states["ada"] == "no_mark"


def test_few_degree_skew_still_marks() -> None:
    book, png = _book_png({"ada"})
    im = Image.open(BytesIO(png)).convert("L")
    skewed = im.rotate(4, resample=Image.Resampling.BICUBIC, fillcolor=255)
    buf = BytesIO()
    skewed.save(buf, format="PNG")
    wire = png_to_wire(buf.getvalue(), book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["ada"] == "mark"


def test_blank_page_skips_warp() -> None:
    out = canonicalize_image(Image.new("L", (WIDTH, HEIGHT), 255))
    assert out.size == (WIDTH, HEIGHT)


def test_style_correlation_without_fiducials() -> None:
    from layout import cached_style_page
    from wire_read import region_fill

    book, png = _book_png({"dan"})
    im = Image.open(BytesIO(png)).convert("L")
    from layout import FIDUCIAL, MARGIN

    draw = ImageDraw.Draw(im)
    draw.rectangle(
        [MARGIN - 8, MARGIN - 8, MARGIN + FIDUCIAL + 8, MARGIN + FIDUCIAL + 8],
        fill=255,
    )
    draw.rectangle(
        [
            WIDTH - MARGIN - FIDUCIAL - 8,
            HEIGHT - MARGIN - FIDUCIAL - 8,
            WIDTH,
            HEIGHT,
        ],
        fill=255,
    )
    shifted = Image.new("L", (WIDTH, HEIGHT), 255)
    shifted.paste(im, (64, 48))
    buf = BytesIO()
    shifted.save(buf, format="PNG")
    raw = buf.getvalue()
    no_book = Image.open(BytesIO(canonicalize_png(raw))).convert("L")
    empty = cached_style_page(book["faces"][0])
    dan = next(
        r for r in book["faces"][0]["selection_regions"] if r["option_id"] == "dan"
    )
    # Without fiducials, warp may leave the mark off the oval (~0 on Arial) or
    # land it (~0.22 on Linux DejaVu). A dumped contest into the oval is higher.
    assert region_fill(no_book, empty, dan) < 0.35
    wire = png_to_wire(raw, book, printed_code=book["printed_code"])
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["dan"] == "mark"
    assert states["ada"] == "no_mark"


_KITCHEN = Path(__file__).resolve().parent / "kitchen"
_WRITEIN_A = "24ad7bb4e8685da516e68ee11d664ccfaa136fd9404b008416648561b5172201"
_WRITEIN_B = "fd3f642054bf1c9ee4f9f4e1098165a99d973dc2cf118a60cab9dd6505fa124d"


@pytest.mark.skipif(
    not (_KITCHEN / "png" / f"{_WRITEIN_A}.png").is_file(),
    reason="kitchen platen PNG not ingested",
)
def test_kitchen_heavy_write_in_registers() -> None:
    book = json.loads((_KITCHEN / "book.json").read_text())
    wires = []
    for sha in (_WRITEIN_A, _WRITEIN_B):
        png = (_KITCHEN / "png" / f"{sha}.png").read_bytes()
        wires.append(png_to_wire(png, book, printed_code="33607d3c-0405-4aca-a4b3-2849ccb42e54"))
    for wire in wires:
        states = {m["option_id"]: m["state"] for m in wire["marks"]}
        write_in = next(k for k in states if k.endswith(":write-in"))
        assert states[write_in] == "mark"
    assert [m["state"] for m in wires[0]["marks"]] == [
        m["state"] for m in wires[1]["marks"]
    ]
