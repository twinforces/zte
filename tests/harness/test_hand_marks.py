"""Sharpie-like oval occupancy: X, light fill, empty. Kitchen-table marks."""

from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from ballot_review import marks_from_fills, option_fills
from hand_marks import kitchen_book, light_tick_on, x_on
from layout import layout_ballot, paint_book_png
from wire_read import png_to_wire


def _book():
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
        "title": "Sharpie Town 2026",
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
    return book, paint_book_png(book, set())


def _oval(book: dict, option_id: str) -> dict:
    for face in book["faces"]:
        for r in face["selection_regions"]:
            if r["option_id"] == option_id:
                return r
    raise AssertionError(option_id)


def _draw(png: bytes, fn) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    fn(im)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _states(book: dict, png: bytes) -> dict:
    wire = png_to_wire(png, book, printed_code=book["printed_code"])
    return {m["option_id"]: m["state"] for m in wire["marks"]}


def test_x_in_oval_is_a_mark() -> None:
    book, empty = _book()
    r = _oval(book, "dan")

    def x(im: Image.Image) -> None:
        d = ImageDraw.Draw(im)
        box = [r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]]
        d.line([box[0], box[1], box[2], box[3]], fill=0, width=8)
        d.line([box[2], box[1], box[0], box[3]], fill=0, width=8)

    states = _states(book, _draw(empty, x))
    assert states["dan"] == "mark"
    assert states["ada"] == "no_mark"


def test_light_blob_at_ten_percent_is_a_mark() -> None:
    book, empty = _book()
    r = _oval(book, "ada")

    def blob(im: Image.Image) -> None:
        d = ImageDraw.Draw(im)
        cx = r["x"] + r["width"] // 2
        cy = r["y"] + r["height"] // 2
        d.ellipse([cx - 12, cy - 8, cx + 12, cy + 8], fill=0)

    states = _states(book, _draw(empty, blob))
    assert states["ada"] == "mark"
    assert states["dan"] == "no_mark"


def test_threshold_knob_flips_light_tick_not_heavy_x() -> None:
    book = kitchen_book()
    light = light_tick_on(book, "ada")
    heavy = x_on(book, "dan")
    light_fills = option_fills(light, book)
    heavy_fills = option_fills(heavy, book)
    ada = light_fills["ada"]
    assert ada >= 0.10
    low = max(0.05, round(ada - 0.02, 2))
    high = min(0.9, round(ada + 0.15, 2))
    assert marks_from_fills(light_fills, low)["ada"] == "mark"
    assert marks_from_fills(light_fills, high)["ada"] == "no_mark"
    assert marks_from_fills(heavy_fills, high)["dan"] == "mark"
    raised = png_to_wire(
        light, book, printed_code=book["printed_code"], mark_fill_threshold=high
    )
    assert {m["option_id"]: m["state"] for m in raised["marks"]}["ada"] == "no_mark"
    still = png_to_wire(
        heavy, book, printed_code=book["printed_code"], mark_fill_threshold=high
    )
    assert {m["option_id"]: m["state"] for m in still["marks"]}["dan"] == "mark"
