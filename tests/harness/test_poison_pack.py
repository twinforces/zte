"""Kitchen poison pack: duplicate U and a bad QR signature. One pile, not atoms."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from http_helpers import cmd, commit_cmd
from layout import layout_ballot, paint_book_png, stamp_book, style_page_hash
from poison import poison_pack
from print_ipp import MemoryPrintDriver
from sheet_sign import (
    new_issue_key,
    public_key_raw_hex,
    verify_sheet_payload,
)

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_poison", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _style():
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
        "title": "Poison Town 2026",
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


def test_poison_pack_is_clone_plus_forged_sig() -> None:
    style = _style()
    key = new_issue_key()
    issued = stamp_book(style, style["printed_code"], issue_key=key)
    pack = poison_pack(style, clone_printed=issued["printed_code"], issue_key=key)
    kinds = [p["kind"] for p in pack]
    assert kinds == ["duplicate_u", "bad_signature"]
    clone = next(p for p in pack if p["kind"] == "duplicate_u")
    forged = next(p for p in pack if p["kind"] == "bad_signature")
    assert clone["printed_code"] == issued["printed_code"]
    assert forged["printed_code"] != issued["printed_code"]
    pub = key.public_key()
    face = issued["faces"][0]
    geom = style_page_hash(face)
    sid = issued["ballot_style_id"]
    assert verify_sheet_payload(clone["payloads"][0], pub, sid, geom)["ok"] is True
    assert verify_sheet_payload(forged["payloads"][0], pub, sid, geom)["ok"] is False


def test_capture_shouts_duplicate_and_bad_sig_without_failing_boxes() -> None:
    style = _style()
    key = new_issue_key()
    u = style["printed_code"]
    legit = paint_book_png(stamp_book(style, u, issue_key=key), {"dan"})
    pack = poison_pack(style, clone_printed=u, issue_key=key)
    clone = next(p for p in pack if p["kind"] == "duplicate_u")
    forged = next(p for p in pack if p["kind"] == "bad_signature")
    clone_png = paint_book_png(clone["book"], {"dan"})
    forged_png = paint_book_png(forged["book"], {"dan"})
    client = TestClient(_capture_create_app()())
    pub = public_key_raw_hex(key)

    def commit(png: bytes) -> dict:
        digest = client.put("/objects", content=png).json()["png_sha256"]
        r = client.post(
            "/commands/CommitImagePair",
            json={
                "body": {
                    "png_sha256_a": digest,
                    "png_sha256_b": digest,
                    "book": style,
                    "vote_for": {"mayor": 1},
                    "issue_public_key_hex": pub,
                }
            },
        )
        assert r.status_code == 200, r.text
        return r.json()

    first = commit(legit)
    assert first["duplicate_sheets"] == []
    assert first["bad_signatures"] == []
    stuffed = commit(clone_png)
    assert stuffed["duplicate_sheets"]
    assert stuffed["duplicate_sheets"][0]["@type"] == "ZTE.DuplicateSheetEvent"
    assert stuffed["body"]["wire"]["ballot_id"] == u
    fake = commit(forged_png)
    assert fake["bad_signatures"]
    assert fake["bad_signatures"][0]["@type"] == "ZTE.BadSheetSignature"
    sig = client.get("/queries/BadSheetSignature")
    assert sig.status_code == 200
    assert sig.json()["body"]["@type"] == "ZTE.BadSheetSignature"
    listed = client.get("/queries/ImageSet").json()["body"]
    assert listed["duplicate_sheets"]
    assert listed["bad_signatures"]
    assert len(listed["commitments"]) == 3


def test_print_poison_batch_does_not_mint_inventory() -> None:
    printer = MemoryPrintDriver()
    client = TestClient(create_app(":memory:", print_driver=printer))
    denied = cmd(client, "PrintPoisonBatch", "party-a", {})
    assert denied.status_code == 403
    missing = cmd(client, "PrintPoisonBatch", "gov", {"printer_id": "memory"})
    assert missing.status_code == 404
    issued = commit_cmd(client, "IssueBallotSheet", {"precinct_id": "p1"})
    before_jobs = len(printer.jobs)
    out = commit_cmd(
        client,
        "PrintPoisonBatch",
        {
            "precinct_id": "p1",
            "printer_id": "memory",
            "clone_printed_code": issued["printed_code"],
        },
    )
    assert out["count"] == 2
    kinds = [s["kind"] for s in out["sheets"]]
    assert kinds == ["duplicate_u", "bad_signature"]
    clone = next(s for s in out["sheets"] if s["kind"] == "duplicate_u")
    assert clone["printed_code"] == issued["printed_code"]
    assert len(printer.jobs) == before_jobs + 2
    second = commit_cmd(client, "IssueBallotSheet", {"precinct_id": "p1"})
    assert second["printed_code"] != issued["printed_code"]
