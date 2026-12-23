"""In-person overrides mail. Same U twice is still stuffing."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from close import precinct_close

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location(
        "zte_capture_app_absentee", _CAPTURE_APP
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict, actor: str = "gov"):
    return client.post(
        f"/commands/{name}",
        json={"meta": {"actor_key_id": actor}, "body": body},
    )


def _accept_mail(client: TestClient, printed: str):
    r = _cmd(
        client,
        "RecordSignatureReview",
        {"printed_code": printed, "tier": 1, "outcome": "match", "party_id": "DEM"},
        actor="party-a",
    )
    assert r.status_code == 200, r.text
    return r


def test_mail_only_night_count_is_one_person() -> None:
    people, sheets = precinct_close(
        check_ins=[],
        issued=[{"person_id": "p1", "printed_code": "Um", "channel": "mail"}],
        walkaways=[],
        voids=[],
        provisionals=[],
        committed_codes=["Um"],
    )
    assert people.successful_votes == 1
    assert people.checked_in == 1
    assert people.balanced()
    assert sheets.cast_counted == 1
    assert sheets.mail_outstanding == 0
    assert sheets.balanced()


def test_outstanding_mail_is_sheet_inventory_not_a_person() -> None:
    people, sheets = precinct_close(
        check_ins=[],
        issued=[{"person_id": "p1", "printed_code": "Um", "channel": "mail"}],
        walkaways=[],
        voids=[],
        provisionals=[],
        committed_codes=[],
    )
    assert people.successful_votes == 0
    assert people.checked_in == 0
    assert people.balanced()
    assert sheets.mail_outstanding == 1
    assert sheets.balanced()


def test_door_supersedes_counted_mail() -> None:
    people, sheets = precinct_close(
        check_ins=["p1"],
        issued=[
            {"person_id": "p1", "printed_code": "Um", "channel": "mail"},
            {"person_id": "p1", "printed_code": "Up", "channel": "precinct"},
        ],
        walkaways=[],
        voids=[{"printed_code": "Um", "reason": "absentee_superseded"}],
        provisionals=[],
        committed_codes=["Um", "Up"],
    )
    assert people.successful_votes == 1
    assert people.checked_in == 1
    assert people.balanced()
    assert sheets.cast_counted == 1
    assert sheets.spoiled_or_voided == 1
    assert sheets.balanced()


def test_http_in_person_overrides_night_mail() -> None:
    client = TestClient(_capture_create_app()())
    assert (
        _cmd(
            client,
            "RecordMailReceived",
            {"person_id": "ann", "printed_code": "Um"},
        ).status_code
        == 200
    )
    _accept_mail(client, "Um")
    counted = _cmd(client, "RecordMailCounted", {"printed_code": "Um"})
    assert counted.status_code == 200
    night = client.get("/queries/PrecinctClose").json()["body"]
    assert night["people"]["successful_votes"] == 1
    assert _cmd(client, "RecordCheckIn", {"person_id": "ann"}).status_code == 200
    issued = _cmd(
        client,
        "RecordBallotIssued",
        {"person_id": "ann", "printed_code": "Up"},
    )
    assert issued.status_code == 200
    listed = client.get("/queries/AbsenteeReconciliation").json()["body"]
    assert listed["@type"] == "ZTE.AbsenteeReconciliationList"
    assert len(listed["reconciliations"]) == 1
    rec = listed["reconciliations"][0]
    assert rec["mail_u"] == "Um"
    assert rec["precinct_u"] == "Up"
    assert rec["night_included"] is True
    one = client.get("/queries/AbsenteeReconciliation", params={"id": "ann"})
    assert one.json()["body"]["person_id"] == "ann"
    close = client.get("/queries/PrecinctClose").json()["body"]
    assert close["people"]["successful_votes"] == 0
    client.app.state.commitments.append(
        {"@type": "ZTE.ImageCommitment", "pair_id": "Up", "wire": {"ballot_id": "Up"}}
    )
    after = client.get("/queries/PrecinctClose").json()["body"]
    assert after["people"]["successful_votes"] == 1
    assert after["people"]["balanced"] is True
    assert after["sheets"]["spoiled_or_voided"] == 1


def test_http_mail_after_door_is_rejected() -> None:
    client = TestClient(_capture_create_app()())
    _cmd(client, "RecordCheckIn", {"person_id": "bob"})
    _cmd(client, "RecordBallotIssued", {"person_id": "bob", "printed_code": "Up"})
    late = _cmd(
        client,
        "RecordMailReceived",
        {"person_id": "bob", "printed_code": "Um"},
    )
    assert late.status_code == 409
    assert late.json()["code"] == "already_voted_in_person"


def test_http_duplicate_u_is_still_stuffing() -> None:
    client = TestClient(_capture_create_app()())
    _cmd(
        client,
        "RecordMailReceived",
        {"person_id": "c", "printed_code": "U-same"},
    )
    clone = _cmd(
        client,
        "RecordMailReceived",
        {"person_id": "d", "printed_code": "U-same"},
    )
    assert clone.status_code == 409
    assert clone.json()["code"] == "duplicate_u"
    _cmd(client, "RecordCheckIn", {"person_id": "c"})
    door_clone = _cmd(
        client,
        "RecordBallotIssued",
        {"person_id": "c", "printed_code": "U-same"},
    )
    assert door_clone.status_code == 409
    assert door_clone.json()["code"] == "duplicate_u"


def test_http_second_door_checkin_still_wins_first() -> None:
    client = TestClient(_capture_create_app()())
    _cmd(
        client,
        "RecordMailReceived",
        {"person_id": "dee", "printed_code": "Um"},
    )
    _accept_mail(client, "Um")
    _cmd(client, "RecordMailCounted", {"printed_code": "Um"})
    assert _cmd(client, "RecordCheckIn", {"person_id": "dee"}).status_code == 200
    again = _cmd(client, "RecordCheckIn", {"person_id": "dee"})
    assert again.status_code == 409
    assert again.json()["code"] == "duplicate_checkin"


def test_http_reconcile_is_idempotent() -> None:
    client = TestClient(_capture_create_app()())
    _cmd(client, "RecordMailReceived", {"person_id": "e", "printed_code": "Um"})
    _accept_mail(client, "Um")
    _cmd(client, "RecordMailCounted", {"printed_code": "Um"})
    _cmd(client, "RecordCheckIn", {"person_id": "e"})
    _cmd(client, "RecordBallotIssued", {"person_id": "e", "printed_code": "Up"})
    again = _cmd(
        client,
        "ReconcileAbsentee",
        {"person_id": "e", "mail_u": "Um", "precinct_u": "Up"},
    )
    assert again.status_code == 200
    listed = client.get("/queries/AbsenteeReconciliation").json()["body"]
    assert len(listed["reconciliations"]) == 1
