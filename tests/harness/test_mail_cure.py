"""Envelope signature review is the dual-control desk. Not NVRA 3-of-5."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_cure", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict, actor: str = "gov"):
    return client.post(
        f"/commands/{name}",
        json={"meta": {"actor_key_id": actor}, "body": body},
    )


def _receive(client: TestClient, printed: str = "Um") -> None:
    r = _cmd(client, "RecordMailReceived", {"person_id": "ann", "printed_code": printed})
    assert r.status_code == 200, r.text


def test_count_refuses_until_envelope_accepted() -> None:
    client = TestClient(_capture_create_app()())
    _receive(client)
    denied = _cmd(client, "RecordMailCounted", {"printed_code": "Um"})
    assert denied.status_code == 409
    assert denied.json()["code"] == "not_accepted"


def test_obvious_match_is_one_official() -> None:
    client = TestClient(_capture_create_app()())
    _receive(client)
    r = _cmd(
        client,
        "RecordSignatureReview",
        {"printed_code": "Um", "tier": 1, "outcome": "match", "party_id": "DEM"},
        actor="party-a",
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "accepted"
    counted = _cmd(client, "RecordMailCounted", {"printed_code": "Um"})
    assert counted.status_code == 200, counted.text


def test_mismatch_needs_second_party() -> None:
    client = TestClient(_capture_create_app()())
    _receive(client)
    t1 = _cmd(
        client,
        "RecordSignatureReview",
        {"printed_code": "Um", "outcome": "mismatch", "party_id": "DEM"},
        actor="party-a",
    )
    assert t1.json()["status"] == "needs_tier2"
    same = _cmd(
        client,
        "RecordSignatureReview",
        {"printed_code": "Um", "tier": 2, "outcome": "mismatch", "party_id": "DEM"},
        actor="party-b",
    )
    assert same.status_code == 409
    assert same.json()["code"] == "same_party"
    same_key = _cmd(
        client,
        "RecordSignatureReview",
        {"printed_code": "Um", "tier": 2, "outcome": "mismatch", "party_id": "REP"},
        actor="party-a",
    )
    assert same_key.status_code == 409
    assert same_key.json()["code"] == "same_key"
    t2 = _cmd(
        client,
        "RecordSignatureReview",
        {"printed_code": "Um", "tier": 2, "outcome": "mismatch", "party_id": "REP"},
        actor="party-b",
    )
    assert t2.status_code == 200, t2.text
    assert t2.json()["status"] == "challenged"


def test_cure_path_accepts_after_voter_returns() -> None:
    client = TestClient(_capture_create_app()())
    _receive(client)
    _cmd(
        client,
        "RecordSignatureReview",
        {"printed_code": "Um", "outcome": "unsigned", "party_id": "DEM"},
        actor="party-a",
    )
    _cmd(
        client,
        "RecordSignatureReview",
        {"printed_code": "Um", "tier": 2, "outcome": "unsigned", "party_id": "REP"},
        actor="party-b",
    )
    notice = _cmd(client, "RecordCureNotice", {"printed_code": "Um"})
    assert notice.json()["status"] == "notice_sent"
    cured = _cmd(client, "RecordCureReceived", {"printed_code": "Um"})
    assert cured.json()["status"] == "cure_received"
    acc = _cmd(
        client,
        "AcceptMailEnvelope",
        {"printed_code": "Um", "party_id": "DEM"},
        actor="gov",
    )
    assert acc.status_code == 200, acc.text
    assert acc.json()["status"] == "accepted"
    q = client.get("/queries/MailEnvelopeQueue").json()["body"]
    assert q["cure_policy"]["cure_days_after_election"] == 21
    assert q["envelopes"][0]["status"] == "accepted"
