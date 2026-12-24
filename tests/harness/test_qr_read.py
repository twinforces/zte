"""Sheet identity comes from the QR on the PNG, not a clerk field."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png, stamp_book
from qr_read import read_printed_code, read_qr_payloads
from sheet_sign import new_issue_key, parse_sheet_payload

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_qr", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _spec(printed: str = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee") -> dict:
    return {
        "ballot_style_id": "style-demo",
        "printed_code": printed,
        "title": "QR Town 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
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


def test_ll_qr_names_the_sheet_when_ur_is_gone() -> None:
    from PIL import Image, ImageDraw
    from io import BytesIO

    book, errors = layout_ballot(_spec())
    assert errors == []
    png = paint_book_png(book)
    im = Image.open(BytesIO(png)).convert("L")
    ur = next(b for b in book["faces"][0]["barcodes"] if b["corner"] == "ur")
    draw = ImageDraw.Draw(im)
    draw.rectangle(
        [ur["x"] - 8, ur["y"] - 8, ur["x"] + ur["width"] + 8, ur["y"] + ur["height"] + 8],
        fill=255,
    )
    buf = BytesIO()
    im.save(buf, format="PNG")
    assert read_printed_code(buf.getvalue(), book) == book["printed_code"]


def test_unsigned_qr_names_the_sheet() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    png = paint_book_png(book)
    assert read_printed_code(png, book) == book["printed_code"]
    assert read_qr_payloads(png, book)[0] == f"{book['printed_code']}/p1"


def test_signed_qr_still_names_u() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    key = new_issue_key()
    stamped = stamp_book(book, book["printed_code"], issue_key=key)
    png = paint_book_png(stamped)
    payload = read_qr_payloads(png, stamped)[0]
    parsed = parse_sheet_payload(payload)
    assert parsed is not None
    assert parsed["printed_code"] == book["printed_code"]
    assert read_printed_code(png, stamped) == book["printed_code"]


def test_commit_pair_reads_qr_not_clerk_u() -> None:
    book, errors = layout_ballot(_spec())
    assert errors == []
    png = paint_book_png(book, {"dan"})
    client = TestClient(_capture_create_app()())
    digest = client.put("/objects", content=png).json()["png_sha256"]
    r = client.post(
        "/commands/CommitImagePair",
        json={
            "body": {
                "pair_id": "qr-1",
                "png_sha256_a": digest,
                "png_sha256_b": digest,
                "book": book,
                "vote_for": {"mayor": 1},
            }
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["body"]["wire"]["ballot_id"] == book["printed_code"]
