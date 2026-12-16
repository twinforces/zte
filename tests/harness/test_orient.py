"""Wrong-way platen scans rotate onto the published grid."""

from __future__ import annotations

from io import BytesIO

from PIL import Image

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import HEIGHT, WIDTH, layout_ballot, paint_book_png
from orient import canonicalize_png, fiducial_ccw, to_letter
from qr_read import read_printed_code
from wire_read import png_to_wire


def _book_png(marked: set[str] | None = None) -> tuple[dict, bytes]:
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
        "title": "Kitchen Table 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🦊"},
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
                        "sequence": ["🦊", "💀"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada Lovelace",
                        "party_id": "a",
                        "sequence": ["🦊", "🎃"],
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
