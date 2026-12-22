"""WireBallot occupancy PNGs, sharded by contest. No handwriting."""

from __future__ import annotations

from io import BytesIO
from itertools import permutations

from PIL import Image

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import HEIGHT, WIDTH, layout_ballot
from wire_fixtures import FULL_SHARD_MAX, fixture_suite


def _mayor_spec(**extra):
    body = {
        "ballot_style_id": "style-fixtures",
        "printed_code": "U-FIX-1",
        "title": "Fixture Municipal 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "vote_for": 1,
                "write_in": True,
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
    body.update(extra)
    return body


def test_two_named_plus_write_in_is_full_shard() -> None:
    book, errors = layout_ballot(_mayor_spec())
    assert errors == []
    suite = fixture_suite(book, {"mayor": 1})
    # 3 ovals → 8 occupancy patterns. Other contests none.
    assert len(suite) == 8
    option_ids = {r["option_id"] for r in book["faces"][0]["selection_regions"]}
    assert option_ids == {"dan", "ada", "mayor:write-in"}
    seen = set()
    for fx in suite:
        wire = fx["wire"]
        assert wire["@type"] == "ZTE.WireBallot"
        assert wire["ballot_id"] == "U-FIX-1"
        assert len(wire["id"]) == 36 and wire["id"][14] == "4"
        states = tuple(m["state"] for m in wire["marks"])
        assert states not in seen
        seen.add(states)
        assert {m["option_id"] for m in wire["marks"]} == option_ids
        assert fx["png_sha256"] == __import__("hashlib").sha256(fx["png"]).hexdigest()
        n_mark = sum(1 for m in wire["marks"] if m["state"] == "mark")
        assert fx["expected_fail"] == (n_mark > 1)
        assert fx["undervote"] == (n_mark < 1)
    assert len(seen) == 8


def test_filled_oval_is_ink_empty_is_paper() -> None:
    book, errors = layout_ballot(_mayor_spec())
    assert errors == []
    suite = fixture_suite(book, {"mayor": 1})
    dan = next(
        r for r in book["faces"][0]["selection_regions"] if r["option_id"] == "dan"
    )
    cx = dan["x"] + dan["width"] // 2
    cy = dan["y"] + dan["height"] // 2
    marked = next(
        fx
        for fx in suite
        if any(
            m["option_id"] == "dan" and m["state"] == "mark" for m in fx["wire"]["marks"]
        )
        and sum(m["state"] == "mark" for m in fx["wire"]["marks"]) == 1
    )
    empty = next(
        fx
        for fx in suite
        if all(m["state"] == "no_mark" for m in fx["wire"]["marks"])
    )
    im_m = Image.open(BytesIO(marked["png"]))
    im_e = Image.open(BytesIO(empty["png"]))
    assert im_m.size == (WIDTH, HEIGHT)
    assert im_m.getpixel((cx, cy)) < 40
    assert im_e.getpixel((cx, cy)) > 200
    wi = next(
        r
        for r in book["faces"][0]["selection_regions"]
        if r["option_id"] == "mayor:write-in"
    )
    boxes = book["faces"][0]["write_in_boxes"]
    box = boxes[0]
    # Occupancy fill does not scribble the handwriting crop.
    wcx = box["x"] + box["width"] // 2
    wcy = box["y"] + box["height"] // 2
    wi_mark = next(
        fx
        for fx in suite
        if any(
            m["option_id"] == "mayor:write-in" and m["state"] == "mark"
            for m in fx["wire"]["marks"]
        )
        and sum(m["state"] == "mark" for m in fx["wire"]["marks"]) == 1
    )
    im_w = Image.open(BytesIO(wi_mark["png"]))
    ox = wi["x"] + wi["width"] // 2
    oy = wi["y"] + wi["height"] // 2
    assert im_w.getpixel((ox, oy)) < 40
    assert im_w.getpixel((wcx, wcy)) > 200


def test_large_contest_shards_without_2n() -> None:
    pairs = list(permutations(SLOPPY_EXAMPLE_ALLOW_LIST, 2))
    n = FULL_SHARD_MAX + 1
    contests = [
        {
            "id": "board",
            "name": "Board",
            "vote_for": 1,
            "options": [
                {
                    "id": f"b{i}",
                    "name": f"Cand {i}",
                    "sequence": list(pairs[i]),
                }
                for i in range(n)
            ],
        }
    ]
    book, errors = layout_ballot(
        {
            "ballot_style_id": "style-big",
            "printed_code": "U-BIG-1",
            "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
            "party_glyph": {},
            "contests": contests,
        }
    )
    assert errors == []
    suite = fixture_suite(book, {"board": 1})
    # empty + n singles + C(n,2) pairs + all-marked
    expect = 1 + n + n * (n - 1) // 2 + 1
    assert len(suite) == expect
    assert len(suite) < (1 << n)
    ids = {r["option_id"] for f in book["faces"] for r in f["selection_regions"]}
    assert len(ids) == n
    for fx in suite:
        assert {m["option_id"] for m in fx["wire"]["marks"]} == ids
