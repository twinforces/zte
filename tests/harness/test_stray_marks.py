"""Ink outside ovals is a stray event. Dual-scan still agrees on boxes."""

from __future__ import annotations

import importlib.util
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import HEIGHT, layout_ballot, paint_book_png
from stray import STRAY_MIN_PIXELS, detect_stray
from wire_read import png_to_wire, wires_agree

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_stray", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _book(*, write_in: bool = False):
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
        "title": "Stray Town 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🦊"},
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
    return book, paint_book_png(book, {"dan"})


def _scribble(png: bytes) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    d = ImageDraw.Draw(im)
    y = HEIGHT // 2
    d.line([(40, y), (220, y + 40)], fill=0, width=10)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _dot(png: bytes) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    im.putpixel((10, HEIGHT // 2), 0)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_one_dust_pixel_is_not_a_stray() -> None:
    book, marked = _book()
    dusty = _dot(marked)
    assert detect_stray(dusty, book, book["printed_code"]) is None
    assert wires_agree(
        png_to_wire(marked, book, printed_code=book["printed_code"]),
        png_to_wire(dusty, book, printed_code=book["printed_code"]),
    )


def test_sharpie_outside_oval_is_a_stray() -> None:
    book, marked = _book()
    dirty = _scribble(marked)
    ev = detect_stray(dirty, book, book["printed_code"])
    assert ev is not None
    assert ev["@type"] == "ZTE.StrayMarkEvent"
    assert ev["extra_pixels"] >= STRAY_MIN_PIXELS
    a = png_to_wire(marked, book, printed_code=book["printed_code"])
    b = png_to_wire(dirty, book, printed_code=book["printed_code"])
    assert wires_agree(a, b)
    assert {m["option_id"]: m["state"] for m in b["marks"]}["dan"] == "mark"


def test_ink_in_write_in_crop_is_not_stray() -> None:
    book, marked = _book(write_in=True)
    boxes = []
    for face in book["faces"]:
        boxes.extend(face.get("write_in_boxes") or [])
    assert boxes
    box = boxes[0]
    im = Image.open(BytesIO(marked)).convert("L")
    d = ImageDraw.Draw(im)
    d.line(
        [
            (box["x"] + 8, box["y"] + 4),
            (box["x"] + box["width"] - 8, box["y"] + box["height"] - 4),
        ],
        fill=0,
        width=4,
    )
    buf = BytesIO()
    im.save(buf, format="PNG")
    assert detect_stray(buf.getvalue(), book, book["printed_code"]) is None


def test_commit_pair_records_stray_and_still_commits() -> None:
    book, marked = _book()
    dirty = _scribble(marked)
    client = TestClient(_capture_create_app()())
    a = client.put("/objects", content=marked).json()["png_sha256"]
    b = client.put("/objects", content=dirty).json()["png_sha256"]
    r = client.post(
        "/commands/CommitImagePair",
        json={
            "body": {
                "png_sha256_a": a,
                "png_sha256_b": b,
                "book": book,
                "vote_for": {"mayor": 1},
            }
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["stray_marks"]
    sub = r.json()["substitution"]
    assert sub["@type"] == "ZTE.ImageSubstitution"
    assert sub["original_png_sha256"] == b
    assert sub["cleaned_png_sha256"] != b
    cleaned = client.get(f"/objects/{sub['cleaned_png_sha256']}")
    assert cleaned.status_code == 200
    assert detect_stray(cleaned.content, book, book["printed_code"]) is None
    listed = client.get("/queries/ImageSet").json()["body"]
    assert listed["stray_marks"]
    assert listed["commitments"]
    assert listed["substitutions"]
