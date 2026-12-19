"""NIST catalog objects ZTE serves. Refusals live in docs/architecture/NIST_NO.md."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd, commit_cmd, commit_register


def test_reporting_unit_is_gov_catalog(client: TestClient) -> None:
    denied = cmd(
        client,
        "DefineReportingUnit",
        "party-a",
        {"Type": "precinct", "name": "101"},
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "gov_required"
    r = cmd(
        client,
        "DefineReportingUnit",
        "gov",
        {"Type": "precinct", "name": "101", "latitude": 44.05, "longitude": -123.1},
    )
    assert r.status_code == 200, r.text
    listed = client.get(
        "/queries/ListReportingUnits", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert listed.status_code == 200
    items = listed.json()["body"]["items"]
    live = [u for u in items if u["valid"]]
    assert live[0]["Type"] == "precinct"
    assert live[0]["LatLng"]["Latitude"] == 44.05
    bad = cmd(client, "DefineReportingUnit", "gov", {"Type": "galaxy", "name": "x"})
    assert bad.status_code == 400


def test_retention_kind_and_soft_delete(client: TestClient) -> None:
    contest = commit_cmd(
        client,
        "DefineContest",
        {"name": "Judge Smith", "kind": "retention", "vote_for": 1},
    )
    listed = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    ).json()["body"]["contests"]
    row = [c for c in listed if c["id"] == contest["contest_id"]][0]
    assert row["kind"] == "retention"
    unit = cmd(
        client,
        "DefineReportingUnit",
        "gov",
        {"Type": "county", "name": "Lane"},
    ).json()
    gone = cmd(
        client,
        "SoftDeleteNistObject",
        "gov",
        {"record_id": unit["id"]},
    )
    assert gone.status_code == 200
    items = client.get(
        "/queries/ListReportingUnits", headers={"X-ZTE-Actor-Key-Id": "gov"}
    ).json()["body"]["items"]
    hit = [u for u in items if u["id"] == unit["id"]][0]
    assert hit["valid"] is False


def test_election_event_log_and_participation(client: TestClient) -> None:
    ev = cmd(
        client,
        "RecordElectionEvent",
        "gov",
        {"Type": "StartElection", "Description": "polls open"},
    )
    assert ev.status_code == 200, ev.text
    log = client.get(
        "/queries/ElectionEventLog", headers={"X-ZTE-Actor-Key-Id": "gov"}
    ).json()["body"]
    assert log["@type"] == "EventLogging.ElectionEventLog"
    assert any(e.get("Type") == "StartElection" for e in log["events"])
    vid = commit_register(client, "Ada", "Lovelace")
    part = cmd(
        client,
        "RecordVoterParticipation",
        "gov",
        {"voter_id": vid, "election_name": "2026 general", "channel": "election-day"},
    )
    assert part.status_code == 200, part.text
    listed = client.get(
        "/queries/VoterParticipation",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["items"]
    assert listed[0]["voter_id"] == vid
    recs = client.get(
        "/queries/VoterRecordResults",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert recs["@type"] == "VRI.VoterRecordResults"
    hist = client.get(
        "/queries/RecordHistory",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert hist["@type"] == "ZTE.RecordHistory"
    assert any(line.get("what") == "ZTE.RegisterVoter" for line in hist["lines"])
    assert any(line.get("who") for line in hist["lines"])
    gone = cmd(
        client,
        "SoftDeleteNistObject",
        "gov",
        {"record_id": ev.json()["id"], "reason": "test close"},
    )
    assert gone.status_code == 200
    ev_hist = client.get(
        "/queries/RecordHistory",
        params={"id": ev.json()["id"]},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["lines"]
    assert any(line.get("why") == "test close" for line in ev_hist)
    assert any(r["id"] == vid for r in recs["VoterRecord"])


def test_ballot_request_response_and_office(client: TestClient) -> None:
    vid = commit_register(client, "Bill", "Civic")
    ok = cmd(
        client,
        "RecordBallotRequestResponse",
        "gov",
        {"voter_id": vid, "outcome": "success", "Action": "registration"},
    )
    assert ok.status_code == 200, ok.text
    office = cmd(
        client,
        "DefineOffice",
        "gov",
        {"name": "Mayor", "IsPartisan": True},
    )
    assert office.status_code == 200, office.text
    listed = client.get(
        "/queries/ListOffices", headers={"X-ZTE-Actor-Key-Id": "gov"}
    ).json()["body"]["items"]
    assert listed[0]["Name"]["Text"][0]["Value"] == "Mayor"
