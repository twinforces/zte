"""Red-team fixtures for capture DETECTED rows.

Inject extra paper or a mark flip, assert ImageSet plus people vs sheet close.
IRL shirt and sole-office custody are not tests.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from close import PeopleClose, SheetClose
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png, stamp_book
from poison import poison_pack
from sheet_sign import new_issue_key, public_key_raw_hex

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"

U1 = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
U2 = "bbbbbbbb-bbbb-4ccc-8ddd-ffffffffffff"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_attacks", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _style(printed: str):
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": printed,
        "title": "Attack Town 2026",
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
    return book


def _commit(client: TestClient, png: bytes, book: dict, pub: str | None = None) -> dict:
    digest = client.put("/objects", content=png).json()["png_sha256"]
    body = {
        "png_sha256_a": digest,
        "png_sha256_b": digest,
        "book": book,
        "vote_for": {"mayor": 1},
    }
    if pub:
        body["issue_public_key_hex"] = pub
    r = client.post("/commands/CommitImagePair", json={"body": body})
    return {"status": r.status_code, "json": r.json()}


def test_extra_ballots_after_checkin_are_detected_not_people() -> None:
    """Catalog: extra ballots inserted after check-in → DETECTED."""
    style1 = _style(U1)
    style2 = _style(U2)
    key = new_issue_key()
    pub = public_key_raw_hex(key)
    a = paint_book_png(stamp_book(style1, U1, issue_key=key), {"dan"})
    b = paint_book_png(stamp_book(style2, U2, issue_key=key), {"ada"})
    pack = poison_pack(style1, clone_printed=U1, issue_key=key)
    clone = next(p for p in pack if p["kind"] == "duplicate_u")
    clone_png = paint_book_png(clone["book"], {"dan"})
    client = TestClient(_capture_create_app()())
    assert _commit(client, a, style1, pub)["status"] == 200
    assert _commit(client, b, style2, pub)["status"] == 200
    stuffed = _commit(client, clone_png, style1, pub)
    assert stuffed["status"] == 200
    assert stuffed["json"]["duplicate_sheets"]
    assert stuffed["json"]["duplicate_sheets"][0]["@type"] == "ZTE.DuplicateSheetEvent"
    dup = client.get("/queries/DuplicateSheetEvent", params={"id": U1})
    assert dup.status_code == 200
    assert dup.json()["body"]["printed_code"] == U1
    listed = client.get("/queries/ImageSet").json()["body"]
    unique_u = {c["wire"]["ballot_id"] for c in listed["commitments"]}
    stuffing = len(listed["duplicate_sheets"])
    people = PeopleClose(
        checked_in=2,
        successful_votes=len(unique_u),
        walkaway=0,
        void_unreplaced=0,
        provisional_held=0,
    )
    sheets = SheetClose(
        supplied=2,
        cast_counted=len(listed["commitments"]),
        spoiled_or_voided=0,
        provisional_held=0,
        unused=0,
        stuffing_extra=stuffing,
    )
    assert people.balanced()
    assert people.successful_votes == 2
    assert stuffing == 1
    assert not sheets.balanced()


def test_selective_mark_flip_is_disagreement_not_a_commit() -> None:
    """Catalog: selective scanner under-count → DETECTED (cameras disagree)."""
    book = _style(U1)
    dan = paint_book_png(book, {"dan"})
    ada = paint_book_png(book, {"ada"})
    client = TestClient(_capture_create_app()())
    sha_a = client.put("/objects", content=dan).json()["png_sha256"]
    sha_b = client.put("/objects", content=ada).json()["png_sha256"]
    r = client.post(
        "/commands/CommitImagePair",
        json={
            "body": {
                "png_sha256_a": sha_a,
                "png_sha256_b": sha_b,
                "book": book,
                "vote_for": {"mayor": 1},
            }
        },
    )
    assert r.status_code == 409
    assert r.json()["code"] == "dual_scan_mismatch"
    listed = client.get("/queries/ImageSet").json()["body"]
    assert listed["commitments"] == []
    assert listed["disagreements"]
    people = PeopleClose(
        checked_in=1,
        successful_votes=0,
        walkaway=0,
        void_unreplaced=1,
        provisional_held=0,
    )
    assert people.balanced()
    assert people.successful_votes == 0


def test_unexplained_1005_vs_1000_fails_people_identity() -> None:
    """Last election: door 1000, machine 1005. That remainder is the signal."""
    people = PeopleClose(
        checked_in=1000,
        successful_votes=1005,
        walkaway=0,
        void_unreplaced=0,
        provisional_held=0,
    )
    assert not people.balanced()
    assert people.remainder() == -5
