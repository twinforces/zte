"""List → 300 dpi letter grid. Candidates are election definition, not VRI."""

from __future__ import annotations

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from http_helpers import cmd
from itertools import permutations

from layout import HEIGHT, WIDTH, layout_ballot, paint_book_png, paint_png


def _spec(**extra):
    body = {
        "ballot_style_id": "style-demo",
        "printed_code": "U-DEMO-1",
        "title": "Sample Municipal 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🦊"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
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
    body.update(extra)
    return body


def test_layout_emits_fiducials_barcode_and_ovals() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    assert book["@type"] == "ZTE.BallotBook"
    assert book["page_count"] == 1
    face = book["faces"][0]
    assert face["dpi"] == 300
    assert face["width"] == WIDTH
    assert face["height"] == HEIGHT
    assert face["page"] == 1
    shapes = {f["corner"]: f["shape"] for f in face["fiducials"]}
    assert shapes["ul"] == "square"
    assert shapes["lr"] == "circle"
    assert face["barcode"]["symbology"] == "qr"
    assert face["barcode"]["payload"] == "U-DEMO-1/p1"
    opts = {r["option_id"]: r for r in face["selection_regions"]}
    assert set(opts) == {"dan", "ada"}
    assert opts["dan"]["contest_id"] == "mayor"
    assert opts["dan"]["unit"] == "px"
    assert opts["dan"]["y"] < opts["ada"]["y"]


def test_paint_matches_layout_pixels() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    face = book["faces"][0]
    png = paint_png(face)
    im = Image.open(BytesIO(png))
    assert im.size == (WIDTH, HEIGHT)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    sq = face["fiducials"][0]
    # Interior of the UL square is inked.
    cx = sq["x"] + sq["width"] // 2
    cy = sq["y"] + sq["height"] // 2
    assert im.getpixel((cx, cy)) < 40
    oval = face["selection_regions"][0]
    # Empty oval: center is paper white; a stroke pixel is dark.
    ox = oval["x"] + oval["width"] // 2
    oy = oval["y"] + oval["height"] // 2
    assert im.getpixel((ox, oy)) > 200
    assert im.getpixel((oval["x"] + 2, oy)) < 80


def test_colliding_candidates_do_not_layout() -> None:
    spec = _spec()
    spec["contests"][0]["options"][1]["sequence"] = ["🦊", "💀"]
    book, errors = layout_ballot(spec)
    assert book is None
    assert any(e["code"] == "collision" for e in errors)


def test_missing_u_rejected() -> None:
    book, errors = layout_ballot(_spec(printed_code=""))
    assert book is None
    assert any(e["code"] == "missing_u" for e in errors)


def test_layout_packs_races_then_paginates() -> None:
    pairs = list(permutations(SLOPPY_EXAMPLE_ALLOW_LIST, 2))
    contests = []
    for i in range(16):
        a, b = pairs[i * 2], pairs[i * 2 + 1]
        contests.append(
            {
                "id": f"c{i}",
                "name": f"Race {i}",
                "options": [
                    {"id": f"c{i}a", "name": "Yes", "sequence": list(a)},
                    {"id": f"c{i}b", "name": "No", "sequence": list(b)},
                ],
            }
        )
    book, errors = layout_ballot(_spec(contests=contests, party_glyph={}))
    assert errors == []
    assert book["page_count"] >= 2
    assert book["faces"][0]["page_count"] == book["page_count"]
    payloads = [f["barcode"]["payload"] for f in book["faces"]]
    assert len(set(payloads)) == book["page_count"]
    ids = [r["option_id"] for f in book["faces"] for r in f["selection_regions"]]
    assert len(ids) == 32
    assert len(set(ids)) == 32
    stacked = paint_book_png(book)
    im = Image.open(BytesIO(stacked))
    assert im.size == (WIDTH, HEIGHT * book["page_count"])


def test_registration_does_not_record_candidates(client: TestClient) -> None:
    r = cmd(
        client,
        "RegisterCandidate",
        "gov",
        {"name": "Dan Sullivan", "party_id": "a"},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "unknown_command"
