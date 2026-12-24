"""Style PDF + overlay PDF, then walk the overlay like a two-pass shop."""

from __future__ import annotations

from io import BytesIO

import pytest
from PIL import Image

from layout import (
    cached_style_page,
    compose_print_layers,
    compose_print_layers_png,
    mm_to_px,
    overlay_rects,
    overlay_sheet_ids,
    paint_book_pdf,
    paint_overlay_pdf,
    paint_style_pdf,
    render_overlay_page,
    stamp_book,
)
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot
from qr_read import read_printed_code
from wire_read import png_to_wire, region_fill


def _book(marked: set[str] | None = None) -> dict:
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
    return stamp_book(book, book["printed_code"])


def _layers(book: dict, marked: set[str] | None = None):
    face = book["faces"][0]
    style = cached_style_page(face)
    if marked:
        from layout import _apply_marks

        style = _apply_marks(style.copy(), face, marked)
    overlay = render_overlay_page(face)
    return face, style, overlay


def _png(im: Image.Image) -> bytes:
    buf = BytesIO()
    im.convert("L").save(buf, format="PNG")
    return buf.getvalue()


def test_style_and_overlay_pdfs_are_letter_pdf() -> None:
    book = _book()
    style = paint_style_pdf(book)
    overlay = paint_overlay_pdf(book)
    kitchen = paint_book_pdf(book)
    assert style.startswith(b"%PDF")
    assert overlay.startswith(b"%PDF")
    assert kitchen.startswith(b"%PDF")
    assert style != overlay
    assert kitchen != style


def test_overlay_page_is_white_outside_rects() -> None:
    book = _book()
    face = book["faces"][0]
    ov = render_overlay_page(face)
    rects = overlay_rects(face)
    ink = 0
    stray = 0
    for y in range(0, ov.size[1], 4):
        for x in range(0, ov.size[0], 4):
            if ov.getpixel((x, y)) >= 240:
                continue
            if any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in rects):
                ink += 1
            else:
                stray += 1
    assert ink > 0
    assert stray == 0


def test_aligned_compose_matches_stamp() -> None:
    book = _book()
    face, style, overlay = _layers(book)
    got = compose_print_layers(style, overlay)
    want = overlay_sheet_ids(style, face)
    assert list(got.getdata()) == list(want.getdata())


@pytest.mark.parametrize("mm", [1, 2, 5])
@pytest.mark.parametrize("axis", ["x", "y"])
def test_small_overlay_walk_still_names_u_and_marks(mm: int, axis: str) -> None:
    book = _book()
    _face, style, overlay = _layers(book, {"dan"})
    px = mm_to_px(mm)
    dx = px if axis == "x" else 0
    dy = px if axis == "y" else 0
    png = compose_print_layers_png(style, overlay, dx=dx, dy=dy)
    assert read_printed_code(png, book) == book["printed_code"]
    wire = png_to_wire(png, book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["dan"] == "mark"
    assert states["ada"] == "no_mark"


@pytest.mark.parametrize("dx,dy", [(-1, 0), (1, 0), (0, -1), (0, 1)])
def test_five_mm_overlay_walk_still_names_u(dx: int, dy: int) -> None:
    """UR or LL QR: 5 mm any way still names U. Ovals stay left of UR."""
    book = _book()
    _face, style, overlay = _layers(book, {"dan"})
    png = compose_print_layers_png(
        style, overlay, dx=dx * mm_to_px(5), dy=dy * mm_to_px(5)
    )
    assert read_printed_code(png, book) == book["printed_code"]
    wire = png_to_wire(png, book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["dan"] == "mark"
    assert states["ada"] == "no_mark"


def test_small_overlay_rotation_still_reads() -> None:
    book = _book()
    _face, style, overlay = _layers(book, {"ada"})
    png = compose_print_layers_png(style, overlay, rotation_deg=0.3)
    assert read_printed_code(png, book) == book["printed_code"]
    wire = png_to_wire(png, book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["ada"] == "mark"


def test_small_overlay_scale_still_reads() -> None:
    book = _book()
    _face, style, overlay = _layers(book, {"dan"})
    png = compose_print_layers_png(style, overlay, scale=1.003)
    assert read_printed_code(png, book) == book["printed_code"]
    wire = png_to_wire(png, book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["dan"] == "mark"


def test_qr_walked_onto_oval_is_detected() -> None:
    book = _book()
    face, style, overlay = _layers(book)
    bc = face["barcode"]
    oval = next(r for r in face["selection_regions"] if r["option_id"] == "ada")
    dx = (oval["x"] + oval["width"] // 2) - (bc["x"] + bc["width"] // 2)
    dy = (oval["y"] + oval["height"] // 2) - (bc["y"] + bc["height"] // 2)
    composed = compose_print_layers(style, overlay, dx=dx, dy=dy)
    fill = region_fill(composed, style, oval)
    assert fill > 0.10
    png = _png(composed)
    try:
        code = read_printed_code(png, book)
    except ValueError as exc:
        assert "qr" in str(exc)
        return
    assert code == book["printed_code"]
    wire = png_to_wire(png, book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["ada"] == "mark"


def test_style_shift_overlay_nailed_still_marks() -> None:
    book = _book()
    face, style, overlay = _layers(book, {"dan"})
    shifted = Image.new("L", style.size, 255)
    shifted.paste(style, (48, 36))
    png = compose_print_layers_png(shifted, overlay)
    wire = png_to_wire(png, book)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["dan"] == "mark"
    assert states["ada"] == "no_mark"
