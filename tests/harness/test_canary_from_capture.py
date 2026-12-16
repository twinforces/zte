"""Canary reveal opens only after a live CommitImagePair, not a lab stub."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app as create_reg
from canary import checksum_id
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from http_helpers import cmd
from layout import layout_ballot, paint_book_png
from uuidv7 import uuidv7

HOUR = "2026-12-16T14:00:00Z"
U = "b2886ce1-1075-4432-bbaa-929e74afa4f9"
C = "coupon-secret-not-on-ballot"

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_canary", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _book():
    spec = {
        "ballot_style_id": "style-canary",
        "printed_code": U,
        "title": "Canary Town 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🦊"},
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
    png = paint_book_png(book, {"ada"})
    return book, png


def _stuff(reg: TestClient) -> str:
    slip = uuidv7()
    r = cmd(
        reg,
        "LoadCanaryEnvelope",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": HOUR,
            "slip_ids": [slip],
        },
    )
    assert r.status_code == 200, r.text
    claim = cmd(
        reg,
        "RecordCanaryClaim",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": HOUR,
            "slip_id": slip,
            "coupon_c": C,
            "printed_code": U,
        },
    )
    assert claim.status_code == 200, claim.text
    return slip


def test_reveal_after_commit_image_pair() -> None:
    reg = TestClient(create_reg(":memory:"))
    _stuff(reg)
    early = cmd(reg, "RevealCanary", "gov", {"coupon_c": C, "printed_code": U})
    assert early.status_code == 409
    assert early.json()["code"] == "early_reveal"

    def note(printed_code: str) -> dict:
        r = cmd(reg, "NoteImageCommitment", "gov", {"printed_code": printed_code})
        return {"ok": r.status_code == 200, "status": r.status_code}

    capture = TestClient(_capture_create_app()(note_commitment=note))
    book, png = _book()
    a = capture.put("/objects", content=png).json()["png_sha256"]
    b = capture.put("/objects", content=png).json()["png_sha256"]
    committed = capture.post(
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
    assert committed.status_code == 200, committed.text
    assert committed.json()["commitment_note"]["ok"] is True
    opened = cmd(reg, "RevealCanary", "gov", {"coupon_c": C, "printed_code": U})
    assert opened.status_code == 200, opened.text
    page = reg.get("/queries/CanaryPage", params={"id": checksum_id(C, U)})
    assert page.status_code == 200


def test_mismatch_does_not_note_commitment() -> None:
    noted: list[str] = []

    def note(printed_code: str) -> dict:
        noted.append(printed_code)
        return {"ok": True}

    capture = TestClient(_capture_create_app()(note_commitment=note))
    book, marked = _book()
    other_spec = {
        "ballot_style_id": "style-canary",
        "printed_code": U,
        "title": "Canary Town 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🦊"},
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
    other_book, err = layout_ballot(other_spec)
    assert err == []
    other = paint_book_png(other_book, {"dan"})
    a = capture.put("/objects", content=marked).json()["png_sha256"]
    b = capture.put("/objects", content=other).json()["png_sha256"]
    bad = capture.post(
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
    assert bad.status_code == 409
    assert noted == []
