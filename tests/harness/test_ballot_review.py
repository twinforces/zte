"""Cure desk: oriented PNG, independent interpretations, contact voter."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_review", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict, actor: str = "gov"):
    return client.post(
        f"/commands/{name}",
        json={"meta": {"actor_key_id": actor}, "body": body},
    )


def _book(marked: set[str] | None = None):
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
        "title": "Review Town 2026",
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
    png = paint_book_png(book, marked or {"dan"})
    return book, png


def test_commit_exposes_oriented_review_and_independent_marks() -> None:
    client = TestClient(_capture_create_app()())
    book, png = _book()
    sha = client.put("/objects", content=png).json()["png_sha256"]
    r = _cmd(
        client,
        "CommitImagePair",
        {
            "pair_id": book["printed_code"],
            "png_sha256_a": sha,
            "png_sha256_b": sha,
            "book": book,
            "vote_for": {"mayor": 1},
        },
    )
    assert r.status_code == 200, r.text
    q = client.get("/queries/BallotReviewQueue").json()["body"]
    assert q["@type"] == "ZTE.BallotReviewQueue"
    sheet = q["sheets"][0]
    assert sheet["printed_code"] == book["printed_code"]
    oriented = sheet["oriented_png_sha256"]
    assert oriented
    img = client.get(f"/objects/{oriented}")
    assert img.status_code == 200
    assert img.content[:8] == b"\x89PNG\r\n\x1a\n"
    a = _cmd(
        client,
        "RecordBallotInterpretation",
        {
            "printed_code": book["printed_code"],
            "party_id": "DEM",
            "marks": [
                {"option_id": "dan", "state": "mark"},
                {"option_id": "ada", "state": "no_mark"},
            ],
        },
        actor="party-a",
    )
    assert a.status_code == 200, a.text
    b = _cmd(
        client,
        "RecordBallotInterpretation",
        {
            "printed_code": book["printed_code"],
            "party_id": "REP",
            "marks": [
                {"option_id": "dan", "state": "no_mark"},
                {"option_id": "ada", "state": "mark"},
            ],
        },
        actor="party-b",
    )
    assert b.status_code == 200, b.text
    listed = b.json()["body"]["interpretations"]
    assert len(listed) == 2
    assert listed[0]["marks"] != listed[1]["marks"]
    contact = _cmd(
        client,
        "RecordVoterContact",
        {"printed_code": book["printed_code"], "note": "ask the voter"},
        actor="gov",
    )
    assert contact.status_code == 200, contact.text
    assert contact.json()["review"]["contacts"][0]["note"] == "ask the voter"


def test_dual_scan_mismatch_is_not_uncountable() -> None:
    client = TestClient(_capture_create_app()())
    book, marked = _book({"ada"})
    other = _book({"dan"})[1]
    a = client.put("/objects", content=marked).json()["png_sha256"]
    c = client.put("/objects", content=other).json()["png_sha256"]
    bad = _cmd(
        client,
        "CommitImagePair",
        {
            "pair_id": "pair-review",
            "png_sha256_a": a,
            "png_sha256_b": c,
            "book": book,
            "vote_for": {"mayor": 1},
        },
    )
    assert bad.status_code == 409
    assert bad.json()["code"] == "dual_scan_mismatch"
    assert "uncountable" not in (bad.json().get("message") or "").lower()
    unc = client.get("/queries/UncountableSheets").json()["body"]
    assert unc["sheets"] == []
    review = client.get("/queries/BallotReviewQueue").json()["body"]
    assert review["sheets"]
    assert review["sheets"][0]["oriented_png_sha256"]
