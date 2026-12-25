"""Virtual-election platen: ±10° skew and a 180 flip still count after canonicalize."""

from __future__ import annotations

from io import BytesIO

import pytest
from PIL import Image

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png
from orient import canonicalize_png, canonicalize_then_strip, strip_overlay_png
from qr_read import read_printed_code
from scan_issues import abuse_scan
from wire_read import png_to_wire


def _book_png():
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
    return book, paint_book_png(book, {"dan"})


def test_abuse_is_not_the_clean_raster() -> None:
    _book, png = _book_png()
    abused, issues = abuse_scan(png, seed="sheet-1", skew=-10.0, flip=True)
    assert abused != png
    assert issues["flip_180"] is True
    assert issues["skew_deg"] == -10.0
    im = Image.open(BytesIO(abused))
    assert im.size[0] > 100


def test_ten_degree_and_flip_still_mark_dan() -> None:
    book, png = _book_png()
    for skew, flip in ((-10.0, False), (10.0, False), (-10.0, True), (10.0, True), (0.0, True)):
        abused, _issues = abuse_scan(png, seed="x", skew=skew, flip=flip)
        canon = canonicalize_png(abused, book)
        wire = png_to_wire(canon, book)
        states = {m["option_id"]: m["state"] for m in wire["marks"]}
        assert states["dan"] == "mark", (skew, flip, states)
        assert states["ada"] == "no_mark", (skew, flip, states)


def test_strip_after_orient_drops_u_keeps_marks() -> None:
    book, png = _book_png()
    u = book["printed_code"]
    abused, _ = abuse_scan(png, seed="strip", skew=10.0, flip=False)
    assert read_printed_code(strip_overlay_png(abused, book), book) == u
    stripped = canonicalize_then_strip(abused, book)
    with pytest.raises(ValueError, match="qr_unreadable"):
        read_printed_code(stripped, book)
    wire = png_to_wire(stripped, book, printed_code=u)
    states = {m["option_id"]: m["state"] for m in wire["marks"]}
    assert states["dan"] == "mark"
    assert states["ada"] == "no_mark"
