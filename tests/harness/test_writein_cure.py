"""Write-in cure: humans type names. Autocomplete is prior typed names. No OCR."""

from __future__ import annotations

import base64
import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png
from writein import (
    apply_writein_cure,
    empty_writein_cure,
    normalize_typed_name,
    suggest_typed_names,
)

_APP = Path(__file__).resolve().parents[2] / "services" / "counting" / "app.py"


def _create_app():
    spec = importlib.util.spec_from_file_location("zte_counting_app_cure", _APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict, actor: str = "gov"):
    return client.post(
        f"/commands/{name}",
        json={"meta": {"actor_key_id": actor}, "body": body},
    )


def _mayor():
    spec = {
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
    book, errors = layout_ballot(spec)
    assert errors == []
    return book


def _wire() -> dict:
    return {
        "@type": "ZTE.WireBallot",
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": "ada", "state": "no_mark"},
            {"option_id": "dan", "state": "no_mark"},
            {"option_id": "mayor:write-in", "state": "mark"},
        ],
    }


def test_suggest_typed_names_is_prefix_not_ocr() -> None:
    catalog = ["Pat Lee", "Pat Smith", "Ada Lovelace"]
    assert suggest_typed_names("pat", catalog) == ["Pat Lee", "Pat Smith"]
    assert normalize_typed_name("  Pat   LEE") == "pat lee"


def test_two_typed_names_agree_casefold() -> None:
    row = empty_writein_cure(
        crop_id="c1", ballot_id="U-FIX-1", contest_id="mayor", option_id="mayor:write-in"
    )
    apply_writein_cure(row, {"actor_key_id": "party-a", "party_id": "DEM", "typed_name": "Pat Lee"})
    apply_writein_cure(row, {"actor_key_id": "party-b", "party_id": "REP", "typed_name": "pat  lee"})
    assert row["status"] == "agreed"
    assert row["disagreement"] is None


def test_split_typed_names_are_disagreement() -> None:
    row = empty_writein_cure(
        crop_id="c1", ballot_id="U-FIX-1", contest_id="mayor", option_id="mayor:write-in"
    )
    apply_writein_cure(row, {"actor_key_id": "a", "typed_name": "Pat Lee"})
    apply_writein_cure(row, {"actor_key_id": "b", "typed_name": "Ada Lovelace"})
    assert row["status"] == "disagreed"
    assert row["disagreement"]["@type"] == "ZTE.WriteInDisagreement"


def test_http_cure_autocomplete_and_split() -> None:
    client = TestClient(_create_app()())
    book = _mayor()
    cropped = _cmd(
        client,
        "CropOccupiedWriteIns",
        {
            "book": book,
            "wire": _wire(),
            "png_base64": base64.b64encode(paint_book_png(book, {"mayor:write-in"})).decode(),
        },
    )
    assert cropped.status_code == 200, cropped.text
    cid = cropped.json()["crops"][0]["id"]
    first = _cmd(
        client,
        "RecordWriteInCure",
        {"crop_id": cid, "typed_name": "Pat Lee", "party_id": "DEM"},
        actor="party-a",
    )
    assert first.status_code == 200, first.text
    hints = client.get("/queries/WriteInNameHints", params={"id": "pat"}).json()["body"]
    assert "Pat Lee" in hints["names"]
    queue = client.get("/queries/WriteInCureQueue").json()["body"]
    assert queue["typed_names"] == ["Pat Lee"]
    split = _cmd(
        client,
        "RecordWriteInCure",
        {"crop_id": cid, "typed_name": "Ada Lovelace", "party_id": "REP"},
        actor="party-b",
    )
    assert split.status_code == 409
    assert split.json()["body"]["@type"] == "ZTE.WriteInDisagreement"
    listed = client.get("/queries/WriteInCureQueue").json()["body"]["crops"][0]
    assert listed["status"] == "disagreed"
