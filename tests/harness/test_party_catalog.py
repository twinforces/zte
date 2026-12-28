"""This election's party catalog, register lat/long, clerk card email."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd, commit_cmd


def test_command_meta_why_stamps_history(client: TestClient) -> None:
    r = cmd(
        client,
        "DefineParty",
        "gov",
        {"abbreviation": "WHY", "name": "Why Party"},
        why="Creating ballot",
    )
    assert r.status_code == 200, r.text
    pid = r.json()["party_id"]
    hist = client.get(
        "/queries/RecordHistory",
        params={"id": pid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["lines"]
    assert any(line.get("why") == "Creating ballot" for line in hist)
    assert any(line.get("who") == "gov" for line in hist)


def test_define_party_is_gov_catalog(client: TestClient) -> None:
    denied = cmd(
        client,
        "DefineParty",
        "party-a",
        {"abbreviation": "DEM", "name": "Democratic"},
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "gov_required"
    r = cmd(
        client,
        "DefineParty",
        "gov",
        {"abbreviation": "DEM", "name": "Democratic"},
    )
    assert r.status_code == 200, r.text
    listed = client.get(
        "/queries/ListParties", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert listed.status_code == 200
    parties = listed.json()["body"]["parties"]
    assert [p["abbreviation"] for p in parties if p["valid"]] == ["DEM"]
    clash = cmd(
        client,
        "DefineParty",
        "gov",
        {"abbreviation": "dem", "name": "Other"},
    )
    assert clash.status_code == 409
    contest = commit_cmd(
        client,
        "DefineContest",
        {
            "name": "Governor",
            "kind": "candidate_office",
            "vote_for": 1,
            "PrimaryPartyIds": ["DEM"],
        },
    )
    listed_c = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    ).json()["body"]["contests"]
    gov = [c for c in listed_c if c["id"] == contest["contest_id"]][0]
    assert gov["PrimaryPartyIds"] == ["DEM"]


def test_register_keeps_lat_long_and_building_colocator(client: TestClient) -> None:
    r = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
            "geocode_status": "ok",
            "Voter": {
                "@type": "VRI.Voter",
                "Name": {
                    "@type": "VRI.Name",
                    "FirstName": "Ada",
                    "LastName": "Lovelace",
                },
                "ResidenceAddress": {
                    "@type": "addr.NumberedThoroughfareAddress_type",
                    "CompleteStreetName": "E 8th Ave",
                    "AddressLatitude": 44.04962,
                    "AddressLongitude": -123.10503,
                },
                "Party": {
                    "@type": "VRI.Party",
                    "Name": "Democratic",
                    "Abbreviation": "DEM",
                },
            },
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
    assert off["colocator"] == "LL:44.0496:-123.1050"
    assert off["geocode_status"] == "ok"
    assert off["LatLng"]["Latitude"] == 44.04962
    assert off["Voter"]["Party"]["Abbreviation"] == "DEM"
    public = client.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    assert "colocator" not in str(public)
    assert public == [{"lastname": "Lovelace", "count": 1}]


def test_enroll_maps_card_to_seat_and_email(client: TestClient) -> None:
    denied = cmd(
        client,
        "EnrollHardwareKey",
        "civic",
        {"key_id": "civic-bill", "seat_id": "gov", "email": "bill@example.test"},
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "cannot_enroll"
    extra = cmd(
        client,
        "EnrollHardwareKey",
        "gov",
        {
            "key_id": "gov-lane",
            "seat_id": "gov",
            "role": "clerk",
            "email": "clerk@lane.example.test",
            "precinct_scope": "p1",
        },
    )
    assert extra.status_code == 200, extra.text
    assert extra.json()["email"] == "clerk@lane.example.test"
    listed = client.get(
        "/queries/ListHardwareKeys", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert listed.status_code == 200
    keys = {k["key_id"]: k for k in listed.json()["body"]["keys"]}
    assert keys["gov-lane"]["email"] == "clerk@lane.example.test"
    assert keys["gov-lane"]["role"] == "clerk"
    one = client.get(
        "/queries/HardwareKey",
        params={"id": "gov-lane"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert one["email"] == "clerk@lane.example.test"
