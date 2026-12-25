"""QR authenticity is a signature over random U, not a UUIDv7."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd, commit_cmd
from layout import layout_style, stamp_book, style_page_hash
from sheet_sign import (
    ISSUE_KEY_ALG,
    new_issue_key,
    parse_sheet_payload,
    public_key_from_hex,
    public_key_raw_hex,
    sign_sheet_payload,
    verify_sheet_payload,
)
from uuidv7 import uuid_version, uuidv4, uuidv7


def test_signed_payload_is_v4_not_v7() -> None:
    key = new_issue_key()
    u = uuidv4()
    payload = sign_sheet_payload(key, u, 1, "style-a", "ab" * 32)
    parsed = parse_sheet_payload(payload)
    assert parsed is not None
    assert parsed["printed_code"] == u
    assert uuid_version(parsed["printed_code"]) == 4
    assert uuid_version(parsed["printed_code"]) != 7
    pub = key.public_key()
    assert verify_sheet_payload(payload, pub, "style-a", "ab" * 32)["ok"] is True
    assert verify_sheet_payload(payload, pub, "style-a", "cd" * 32)["ok"] is False
    tampered = payload[:-2] + ("A" if payload[-2] != "A" else "B") + payload[-1]
    assert verify_sheet_payload(tampered, pub, "style-a", "ab" * 32)["ok"] is False


def test_uuidv7_still_refused_as_u() -> None:
    key = new_issue_key()
    spec = {
        "ballot_style_id": "style-sign",
        "title": "Sign",
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "options": [
                    {
                        "id": "dan",
                        "name": "Dan",
                        "party_id": "a",
                        "sequence": ["🐴", "🍎"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada",
                        "party_id": "a",
                        "sequence": ["🐴", "⚽"],
                    },
                ],
            }
        ],
    }
    book, errors = layout_style(spec)
    assert errors == []
    try:
        stamp_book(book, uuidv7(), issue_key=key)
        raise AssertionError("expected timestamped U to fail")
    except ValueError as e:
        assert "UUIDv7" in str(e)


def test_issue_ballot_sheet_must_not_name_a_voter(client: TestClient) -> None:
    bound = cmd(
        client,
        "IssueBallotSheet",
        "gov",
        {"precinct_id": "p1", "person_id": "ann"},
    )
    assert bound.status_code == 400
    assert bound.json()["code"] == "join_on_ledger"
    out = commit_cmd(client, "IssueBallotSheet", {"precinct_id": "p1"})
    assert "person_id" not in out
    assert "voter_id" not in out


def test_issue_ballot_sheet_signs_qr(client: TestClient) -> None:
    denied = cmd(client, "IssueBallotSheet", "party-a", {"precinct_id": "p1"})
    assert denied.status_code == 403
    out = commit_cmd(client, "IssueBallotSheet", {"precinct_id": "p1"})
    assert out["printed_from"] == "precinct"
    assert uuid_version(out["printed_code"]) == 4
    assert out["signature_alg"] == ISSUE_KEY_ALG
    assert out["placeholder"] is True
    assert out["payloads"]
    pub = client.get("/queries/BallotIssuePublicKey").json()["body"]
    assert pub["placeholder"] is True
    key = public_key_from_hex(pub["public_key_hex"])
    preview = client.get(
        "/queries/BallotFacePreview",
        params={"printed_code": out["printed_code"], "precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert preview.status_code == 200
    face = preview.json()["body"]["faces"][0]
    payload = face["barcode"]["payload"]
    assert payload == out["payloads"][0]
    geom = style_page_hash(face)
    checked = verify_sheet_payload(
        payload, key, face["ballot_style_id"], geom
    )
    assert checked["ok"] is True
    assert public_key_raw_hex(key) == pub["public_key_hex"]


def test_bmd_issue_is_paper_out(client: TestClient) -> None:
    dre = cmd(
        client,
        "IssueBallotSheet",
        "gov",
        {"precinct_id": "p1", "printed_from": "dre"},
    )
    assert dre.status_code == 400
    assert dre.json()["code"] == "not_paper"
    out = commit_cmd(
        client,
        "IssueBallotSheet",
        {"precinct_id": "p1", "printed_from": "bmd"},
    )
    assert out["printed_from"] == "bmd"
