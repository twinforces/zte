"""Write-in crops for humans. Occupied oval only. No optical character recognition."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png
from writein import (
    NOT_ON_LIST,
    crop_occupied_writeins,
    resolve_writein_humans,
)

SRC = (
    Path(__file__).resolve().parents[2]
    / "services"
    / "counting"
    / "writein.py"
)


def _mayor_spec():
    return {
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


def _wire(*marked: str) -> dict:
    ids = ["ada", "dan", "mayor:write-in"]
    return {
        "@type": "ZTE.WireBallot",
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": oid, "state": "mark" if oid in marked else "no_mark"}
            for oid in ids
        ],
    }


def _ink_crop(book: dict, png: bytes) -> bytes:
    box = book["faces"][0]["write_in_boxes"][0]
    im = Image.open(BytesIO(png)).convert("L")
    d = ImageDraw.Draw(im)
    d.line(
        [
            (box["x"] + 8, box["y"] + box["height"] // 2),
            (box["x"] + box["width"] - 8, box["y"] + box["height"] // 2),
        ],
        fill=0,
        width=3,
    )
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_occupied_writein_yields_crop_not_oval() -> None:
    book, errors = layout_ballot(_mayor_spec())
    assert errors == []
    png = _ink_crop(book, paint_book_png(book, {"mayor:write-in"}))
    crops = crop_occupied_writeins(book, _wire("mayor:write-in"), png)
    assert len(crops) == 1
    crop = crops[0]
    box = book["faces"][0]["write_in_boxes"][0]
    oval = next(
        r
        for r in book["faces"][0]["selection_regions"]
        if r["option_id"] == "mayor:write-in"
    )
    assert crop["@type"] == "ZTE.WriteInCrop"
    assert crop["option_id"] == "mayor:write-in"
    assert crop["contest_id"] == "mayor"
    assert crop["ballot_id"] == "U-FIX-1"
    assert crop["width"] == box["width"]
    assert crop["height"] == box["height"]
    assert crop["width"] != oval["width"]
    im = Image.open(BytesIO(crop["png"]))
    assert im.size == (box["width"], box["height"])
    assert min(im.getdata()) < 40


def test_empty_writein_oval_has_no_crop() -> None:
    book, errors = layout_ballot(_mayor_spec())
    assert errors == []
    png = paint_book_png(book, {"dan"})
    assert crop_occupied_writeins(book, _wire("dan"), png) == []


def test_humans_agree_on_registered_name() -> None:
    out = resolve_writein_humans(
        [
            {"actor_id": "a", "choice": "write-in-pat"},
            {"actor_id": "b", "choice": "write-in-pat"},
        ],
        ["write-in-pat", "write-in-lee"],
        crop_id="crop-1",
        decided_at="2026-12-16T18:00:00Z",
    )
    assert out["status"] == "agreed"
    assert out["choice"] == "write-in-pat"
    assert out["disagreement"] is None


def test_humans_may_pick_not_on_list() -> None:
    out = resolve_writein_humans(
        [
            {"actor_id": "a", "choice": NOT_ON_LIST},
            {"actor_id": "b", "choice": NOT_ON_LIST},
        ],
        ["write-in-pat"],
        crop_id="crop-2",
        decided_at="2026-12-16T18:00:00Z",
    )
    assert out["choice"] == NOT_ON_LIST


def test_human_disagreement_is_detected() -> None:
    out = resolve_writein_humans(
        [
            {"actor_id": "a", "choice": "write-in-pat"},
            {"actor_id": "b", "choice": "write-in-lee"},
        ],
        ["write-in-pat", "write-in-lee"],
        crop_id="crop-3",
        decided_at="2026-12-16T18:00:01Z",
    )
    assert out["status"] == "disagreed"
    assert out["choice"] is None
    ev = out["disagreement"]
    assert ev["@type"] == "ZTE.WriteInDisagreement"
    assert "no silent majority" in ev["summary"]
    assert ev["choices"] == ["write-in-pat", "write-in-lee"]


def test_unknown_choice_is_refused() -> None:
    with pytest.raises(ValueError, match="pre-registered"):
        resolve_writein_humans(
            [
                {"actor_id": "a", "choice": "invented"},
                {"actor_id": "b", "choice": "invented"},
            ],
            ["write-in-pat"],
            crop_id="crop-4",
        )


def test_writein_module_does_not_read_handwriting() -> None:
    text = SRC.read_text(encoding="utf-8").lower()
    for banned in ("tesseract", "ocr", "easyocr", "vision.imageannotator"):
        assert banned not in text
