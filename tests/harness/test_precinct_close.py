"""Spoil, void, and walk-away are facts. Close is a query. Not auto-void."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from close import precinct_close

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_close", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict):
    return client.post(f"/commands/{name}", json={"body": body})


def test_spoil_then_replacement_query() -> None:
    people, sheets = precinct_close(
        check_ins=["p1"],
        issued=[
            {"person_id": "p1", "printed_code": "U1"},
            {"person_id": "p1", "printed_code": "U2"},
        ],
        walkaways=[],
        voids=[{"printed_code": "U1", "reason": "spoil"}],
        provisionals=[],
        committed_codes=["U2"],
    )
    assert people.balanced()
    assert people.successful_votes == 1
    assert people.void_unreplaced == 0
    assert sheets.spoiled_or_voided == 1
    assert sheets.cast_counted == 1
    assert sheets.supplied == 2
    assert sheets.balanced()


def test_http_walkaway_and_void_unreplaced() -> None:
    app = _capture_create_app()()
    client = TestClient(app)
    assert _cmd(client, "RecordCheckIn", {"person_id": "alice"}).status_code == 200
    assert _cmd(client, "RecordWalkaway", {"person_id": "alice"}).status_code == 200
    assert _cmd(client, "RecordCheckIn", {"person_id": "bob"}).status_code == 200
    assert (
        _cmd(
            client,
            "RecordBallotIssued",
            {"person_id": "bob", "printed_code": "U-bob"},
        ).status_code
        == 200
    )
    voided = _cmd(
        client,
        "RecordSheetVoid",
        {"printed_code": "U-bob", "reason": "fleeing"},
    )
    assert voided.status_code == 200
    assert voided.json()["body"]["@type"] == "ZTE.SheetVoid"
    close = client.get("/queries/PrecinctClose").json()["body"]
    types = {row["Type"] for row in close["BallotCounts"]}
    assert types == {"total", "election-day", "absentee-mail", "provisional"}
    assert close["people"]["checked_in"] == 2
    assert close["people"]["walkaway"] == 1
    assert close["people"]["void_unreplaced"] == 1
    assert close["people"]["successful_votes"] == 0
    assert close["people"]["balanced"] is True
    race = _cmd(client, "TriggerMulligan", {"reason": "voided a sheet"})
    assert race.status_code == 404


def test_http_spoil_replacement_then_commit() -> None:
    app = _capture_create_app()()
    client = TestClient(app)
    _cmd(client, "RecordCheckIn", {"person_id": "carol"})
    _cmd(client, "RecordBallotIssued", {"person_id": "carol", "printed_code": "U1"})
    _cmd(client, "RecordSheetVoid", {"printed_code": "U1", "reason": "spoil"})
    _cmd(client, "RecordBallotIssued", {"person_id": "carol", "printed_code": "U2"})
    app.state.commitments.append(
        {"@type": "ZTE.ImageCommitment", "pair_id": "U2", "wire": {"ballot_id": "U2"}}
    )
    close = client.get("/queries/PrecinctClose").json()["body"]
    assert close["people"]["successful_votes"] == 1
    assert close["people"]["void_unreplaced"] == 0
    assert close["people"]["balanced"] is True
    assert close["sheets"]["spoiled_or_voided"] == 1
    assert close["sheets"]["cast_counted"] == 1


def test_void_reason_is_government_label() -> None:
    client = TestClient(_capture_create_app()())
    _cmd(client, "RecordCheckIn", {"person_id": "d"})
    _cmd(client, "RecordBallotIssued", {"person_id": "d", "printed_code": "U-d"})
    bad = _cmd(client, "RecordSheetVoid", {"printed_code": "U-d", "reason": "mulligan"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "bad_reason"


def test_provisional_held_is_a_log() -> None:
    client = TestClient(_capture_create_app()())
    _cmd(client, "RecordCheckIn", {"person_id": "eve"})
    _cmd(client, "RecordProvisionalHeld", {"person_id": "eve"})
    close = client.get("/queries/PrecinctClose").json()["body"]
    assert close["people"]["provisional_held"] == 1
    assert close["people"]["successful_votes"] == 0
    assert close["people"]["balanced"] is True
