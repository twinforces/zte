"""Public ordinary image is the cached style plus occupancy, not a camera crop."""

from __future__ import annotations

from io import BytesIO

from PIL import Image

from layout import (
    HEIGHT,
    layout_ballot,
    layout_style,
    overlay_rects,
    paint_book_png,
    scrub_from_wire,
    stamp_book,
)
from uuidv7 import uuidv4
from wire_fixtures import fixture_suite


def _spec():
    return {
        "ballot_style_id": "style-scrub",
        "printed_code": "U-SCRUB-1",
        "title": "Scrub 2026",
        "party_glyph": {"a": "🦊"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "write_in": True,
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


def test_scrub_matches_style_plus_marks_not_a_new_geometry() -> None:
    template, errors = layout_style(_spec())
    assert errors == []
    u = uuidv4()
    stamped = stamp_book(template, u)
    wire = {
        "@type": "ZTE.WireBallot",
        "id": uuidv4(),
        "ballot_id": u,
        "marks": [
            {"option_id": "dan", "state": "mark"},
            {"option_id": "ada", "state": "no_mark"},
            {"option_id": "mayor:write-in", "state": "no_mark"},
        ],
    }
    original = "ab" * 32
    png, rec = scrub_from_wire(template, wire, original_png_sha256=original)
    assert rec["@type"] == "ZTE.ImageSubstitution"
    assert rec["original_png_sha256"] == original
    assert rec["cleaned_png_sha256"] == __import__("hashlib").sha256(png).hexdigest()
    assert rec["ballot_id"] == u
    assert rec["style_page_sha256"]
    assert rec["original_png_sha256"] != rec["cleaned_png_sha256"]
    assert png == paint_book_png(stamped, {"dan"})


def test_scrub_write_in_occupancy_has_no_handwriting() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    wire = {
        "@type": "ZTE.WireBallot",
        "id": uuidv4(),
        "ballot_id": "U-SCRUB-1",
        "marks": [
            {"option_id": "dan", "state": "no_mark"},
            {"option_id": "ada", "state": "no_mark"},
            {"option_id": "mayor:write-in", "state": "mark"},
        ],
    }
    png, _rec = scrub_from_wire(book, wire, original_png_sha256="cd" * 32)
    im = Image.open(BytesIO(png))
    box = book["faces"][0]["write_in_boxes"][0]
    # Interior of the handwriting crop stays paper. Occupancy is the oval.
    ix = box["x"] + box["width"] // 2
    iy = box["y"] + box["height"] // 2
    assert im.getpixel((ix, iy)) > 200
    oval = next(
        r
        for r in book["faces"][0]["selection_regions"]
        if r["option_id"] == "mayor:write-in"
    )
    cx = oval["x"] + oval["width"] // 2
    cy = oval["y"] + oval["height"] // 2
    assert im.getpixel((cx, cy)) < 40


def test_two_scrubbed_sheets_share_style_pixels() -> None:
    template, errors = layout_style(_spec())
    assert errors == []
    marks = [
        {"option_id": "dan", "state": "mark"},
        {"option_id": "ada", "state": "no_mark"},
        {"option_id": "mayor:write-in", "state": "no_mark"},
    ]
    a_u, b_u = uuidv4(), uuidv4()
    png_a, _ = scrub_from_wire(
        template,
        {"@type": "ZTE.WireBallot", "id": uuidv4(), "ballot_id": a_u, "marks": marks},
        original_png_sha256="11" * 32,
    )
    png_b, _ = scrub_from_wire(
        template,
        {"@type": "ZTE.WireBallot", "id": uuidv4(), "ballot_id": b_u, "marks": marks},
        original_png_sha256="22" * 32,
    )
    ima = Image.open(BytesIO(png_a))
    imb = Image.open(BytesIO(png_b))
    stamped = stamp_book(template, a_u)
    rects = overlay_rects(stamped["faces"][0])

    def inside(x: int, y: int) -> bool:
        return any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in rects)

    outside = 0
    for y in range(HEIGHT):
        for x in range(stamped["faces"][0]["width"]):
            if ima.getpixel((x, y)) != imb.getpixel((x, y)) and not inside(x, y):
                outside += 1
    assert outside == 0
    assert png_a != png_b


def test_fixture_suite_is_the_scrub_path() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    suite = fixture_suite(book, {"mayor": 1})
    dan_only = next(
        fx
        for fx in suite
        if sum(1 for m in fx["wire"]["marks"] if m["state"] == "mark") == 1
        and any(m["option_id"] == "dan" and m["state"] == "mark" for m in fx["wire"]["marks"])
    )
    png, rec = scrub_from_wire(
        book, dan_only["wire"], original_png_sha256="00" * 32
    )
    assert png == dan_only["png"]
    assert rec["cleaned_png_sha256"] == dan_only["png_sha256"]
