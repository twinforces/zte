"""HTTP contract tests for registration slice 1.

Why these cases: mass patterned roll attacks show on frequencies; one key
cannot write the roll; hard-delete must not exist; cutoff must not silently
rewrite the precinct pollbook.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from http_helpers import cmd, commit_register


def test_health_names_duckdb_fake() -> None:
    r = TestClient(create_app(":memory:")).get("/health")
    assert r.json()["ledger"] == "duckdb"
    assert r.json()["fabric_version"] is None


def test_health_names_fabric_when_pointed_at_gateway() -> None:
    r = TestClient(create_app(":memory:", fabric_gateway="http://127.0.0.1:7474")).get(
        "/health"
    )
    body = r.json()
    assert body["ledger"] == "fabric"
    assert body["fabric_version"] == "2.5.16"


def test_get_queries_are_not_cached(client: TestClient) -> None:
    r = client.get("/queries/PublicAggregates")
    assert "no-store" in r.headers.get("cache-control", "").lower()


def test_hard_delete_is_a_bug(client: TestClient) -> None:
    r = cmd(client, "HardDeleteVoter", "gov", {"record_id": "x"})
    assert r.status_code == 400
    assert r.json()["code"] == "hard_delete_forbidden"


def test_one_seat_cannot_register(client: TestClient) -> None:
    r = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    assert r.json()["status"] == "pending"
    last = client.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    assert last == []


def test_official_record_keeps_vri_person_and_address(client: TestClient) -> None:
    r = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Hedy",
            "family_name": "Lamarr",
            "precinct_id": "p1",
            "Voter": {
                "@type": "VRI.Voter",
                "Name": {
                    "@type": "VRI.Name",
                    "FirstName": "Hedy",
                    "LastName": "Lamarr",
                },
                "ResidenceAddress": {
                    "@type": "addr.NumberedThoroughfareAddress_type",
                    "CompleteAddressNumber": "10",
                    "CompleteStreetName": "Main St",
                    "CompletePlaceName1": "Juneau",
                    "StateName": "AK",
                    "ZipCode": "99801",
                },
                "DateOfBirth": "1914-11-09",
            },
            "HavaIdRequired": True,
            "VoterStatus": "active",
        },
    )
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    done = cmd(client, "EndorsePending", "party-b", {"proposal_id": pid})
    vid = done.json()["voter_id"]
    off = client.get(
        "/queries/OfficialVoterRecord",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert off["Voter"]["ResidenceAddress"]["CompleteStreetName"] == "Main St"
    assert off["Voter"]["DateOfBirth"] == "1914-11-09"
    assert off["HavaIdRequired"] is True
    public = client.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    assert public == [{"lastname": "Lamarr", "count": 1}]


def test_three_of_five_register_bumps_frequencies(client: TestClient) -> None:
    vid = commit_register(client, "Ada", "Lovelace")
    last = client.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    first = client.get("/queries/FirstNameFrequencies").json()["body"]["rows"]
    assert last == [{"lastname": "Lovelace", "count": 1}]
    assert first == [{"firstname": "Ada", "count": 1}]
    pub = client.get("/queries/PublicAggregates").json()["body"]
    assert pub["active_count"] == 1
    assert "Lovelace" not in str(pub) or pub.get("rows") is None
    me = client.get("/queries/PersonalStatus", params={"id": vid}).json()["body"]
    assert me["@type"] == "ZTE.PersonalViewAck"
    assert "Lovelace" not in me.get("note", "")
    off = client.get(
        "/queries/OfficialVoterRecord",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert off.status_code == 200
    assert off.json()["body"]["family_name"] == "Lovelace"
    leak = client.get("/queries/OfficialVoterRecord", params={"id": vid})
    assert leak.status_code == 401
    denied = client.get("/queries/ListVoters")
    assert denied.status_code == 401
    listed = client.get(
        "/queries/ListVoters", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert listed.status_code == 200
    voters = listed.json()["body"]["voters"]
    assert any(v["id"] == vid and v["family_name"] == "Lovelace" for v in voters)
    pubs = client.get(
        "/queries/ListPublishedBallotDefinitions",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert pubs.status_code == 200
    assert pubs.json()["body"]["definitions"] == []


def test_soft_delete_history_and_frequency_drop(client: TestClient) -> None:
    vid = commit_register(client, "Ada", "Lovelace")
    r = cmd(
        client,
        "SoftDeleteVoter",
        "gov",
        {"record_id": vid, "reason": "moved"},
    )
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    done = cmd(client, "EndorsePending", "civic", {"proposal_id": pid})
    assert done.json()["status"] == "accepted"
    last = client.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    assert last == []
    off = client.get(
        "/queries/OfficialVoterRecord",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "auditor"},
    ).json()["body"]
    assert off["valid"] is False
    assert off["family_name"] == "Lovelace"


def test_cutoff_hides_new_from_mirror_not_ledger(client: TestClient) -> None:
    old = commit_register(client, "Old", "Name")
    r = cmd(client, "PublishRollCutoff", "gov", {"cutoff_at": "2026-12-15T20:00:01Z"})
    assert r.status_code == 200
    new = commit_register(client, "New", "Name")
    mirror = client.get("/queries/PrecinctMirror", params={"precinct_id": "p1"}).json()["body"]
    ids = {v["id"] for v in mirror["voters"]}
    assert old in ids
    assert new not in ids
    assert mirror["cutoff_at"] == "2026-12-15T20:00:01Z"
    off = client.get(
        "/queries/OfficialVoterRecord",
        params={"id": new},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert off.status_code == 200


def test_revoke_hardware_key_stops_that_piv(client: TestClient) -> None:
    extra = cmd(client, "EnrollHardwareKey", "gov", {"key_id": "gov-spare", "role": "official"})
    assert extra.status_code == 200, extra.text
    gone = cmd(
        client,
        "RevokeHardwareKey",
        "gov",
        {"key_id": "gov-spare", "reason": "stolen"},
    )
    assert gone.status_code == 200
    assert gone.json()["last_key_for_seat"] is False
    denied = cmd(client, "EnrollHardwareKey", "gov-spare", {"key_id": "gov-spare-2"})
    assert denied.status_code == 401
    listed = client.get(
        "/queries/HardwareKey",
        params={"id": "gov-spare"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert listed.status_code == 200
    assert listed.json()["body"]["valid"] is False
    last = cmd(
        client,
        "RevokeHardwareKey",
        "gov",
        {"key_id": "civic", "reason": "stolen civic card"},
    )
    assert last.status_code == 200
    assert last.json()["last_key_for_seat"] is True
    civic = cmd(client, "EndorsePending", "civic", {"proposal_id": "nope"})
    assert civic.status_code == 401


def test_precinct_scope_refuses_and_star_is_allowed(client: TestClient) -> None:
    extra = cmd(
        client,
        "EnrollHardwareKey",
        "gov",
        {"key_id": "gov-dunes", "role": "official", "precinct_scope": "lane-dunes"},
    )
    assert extra.status_code == 200, extra.text
    listed = client.get(
        "/queries/HardwareKey",
        params={"id": "gov-dunes"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert listed.json()["body"]["precinct_scope"] == "lane-dunes"
    denied = cmd(
        client,
        "RegisterVoter",
        "gov-dunes",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Bill",
            "family_name": "Oak",
            "precinct_id": "lane-oakridge",
        },
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "out_of_scope"
    allowed = cmd(
        client,
        "RegisterVoter",
        "gov-dunes",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Dune",
            "family_name": "Clerk",
            "precinct_id": "lane-dunes",
        },
    )
    assert allowed.status_code == 200
    assert allowed.json()["status"] == "pending"
    star = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Star",
            "family_name": "Troubleshoot",
            "precinct_id": "lane-oakridge",
        },
    )
    assert star.status_code == 200


def test_compensate_command_soft_deletes_without_hard_erase(client: TestClient) -> None:
    vid = commit_register(client, "Undo", "Me", precinct="p1")
    party = cmd(
        client,
        "CompensateCommand",
        "party-a",
        {"target_id": vid, "reason": "wrong precinct"},
    )
    assert party.status_code == 403
    assert party.json()["code"] == "gov_required"
    ok = cmd(
        client,
        "CompensateCommand",
        "gov",
        {"target_id": vid, "reason": "Bill had star and edited p1"},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["status"] == "accepted"
    cid = ok.json()["compensation_id"]
    rec = client.get(
        "/queries/OfficialVoterRecord",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert rec.status_code == 200
    assert rec.json()["body"]["valid"] is False
    listed = client.get(
        "/queries/Compensation",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert listed.status_code == 200
    ids = {c["id"] for c in listed.json()["body"]["compensations"]}
    assert cid in ids
    one = client.get(
        "/queries/Compensation",
        params={"id": cid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert one.status_code == 200
    assert one.json()["body"]["target_id"] == vid
    assert one.json()["body"]["reason"] == "Bill had star and edited p1"
