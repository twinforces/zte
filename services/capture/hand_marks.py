"""Kitchen-table oval ink: X, light tick, and a dual-scan disagreement pair.

These are camera-like PNGs. Thresholds decide occupancy; cameras still succeed.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png

DEFAULT_PRINTED = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"


def kitchen_book(*, printed_code: str = DEFAULT_PRINTED, write_in: bool = False) -> dict:
    spec = {
        "ballot_style_id": "style-hand",
        "printed_code": printed_code,
        "title": "Hand Mark Town 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "vote_for": 1,
                "write_in": write_in,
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
    if errors:
        raise ValueError(errors)
    return book


def oval(book: dict, option_id: str) -> dict:
    for face in book["faces"]:
        for r in face["selection_regions"]:
            if r["option_id"] == option_id:
                return r
    raise KeyError(option_id)


def _draw(png: bytes, fn) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    fn(im)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def draw_x(im: Image.Image, region: dict, *, width: int = 8) -> None:
    d = ImageDraw.Draw(im)
    x, y, w, h = region["x"], region["y"], region["width"], region["height"]
    d.line([x, y, x + w, y + h], fill=0, width=width)
    d.line([x + w, y, x, y + h], fill=0, width=width)


def draw_light_tick(im: Image.Image, region: dict) -> None:
    """Small blob: mark at 10% fill, no_mark if the knob is raised."""
    d = ImageDraw.Draw(im)
    cx = region["x"] + region["width"] // 2
    cy = region["y"] + region["height"] // 2
    d.ellipse([cx - 12, cy - 8, cx + 12, cy + 8], fill=0)


def empty_png(book: dict) -> bytes:
    return paint_book_png(book, set())


def x_on(book: dict, option_id: str) -> bytes:
    r = oval(book, option_id)
    return _draw(empty_png(book), lambda im: draw_x(im, r))


def light_tick_on(book: dict, option_id: str) -> bytes:
    r = oval(book, option_id)
    return _draw(empty_png(book), lambda im: draw_light_tick(im, r))


def disagreement_pair(book: dict | None = None) -> tuple[dict, bytes, bytes]:
    """Same U, two cameras: Ada X vs Dan X. Dual-scan must 409."""
    book = book or kitchen_book()
    return book, x_on(book, "ada"), x_on(book, "dan")


def write_fixture_pngs(dest: Path) -> dict[str, Path]:
    dest.mkdir(parents=True, exist_ok=True)
    book = kitchen_book()
    pair_book, ada, dan = disagreement_pair(book)
    light = light_tick_on(book, "ada")
    heavy = x_on(book, "dan")
    paths = {
        "pass_a_ada.png": ada,
        "pass_b_dan.png": dan,
        "light_tick_ada.png": light,
        "heavy_x_dan.png": heavy,
    }
    written = {}
    for name, blob in paths.items():
        p = dest / name
        p.write_bytes(blob)
        written[name] = p
    (dest / "README.md").write_text(
        "Synthetic kitchen marks for dual-scan disagreement and fill-threshold tests.\n"
        "pass_a_ada vs pass_b_dan share a U and disagree on occupancy.\n"
        "light_tick_ada is a mark at 10% fill and a no-mark if the knob is raised.\n"
        "heavy_x_dan stays a mark at a high threshold.\n"
    )
    del pair_book
    return written
