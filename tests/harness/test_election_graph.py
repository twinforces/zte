"""SubmitElectionDefinition preflights the forest, then appends all or none."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd, commit_cmd


def test_submit_graph_is_gov_clerk(client: TestClient) -> None:
    denied = cmd(client, "SubmitElectionDefinition", "party-a", {"items": []})
    assert denied.status_code == 403
    assert denied.json()["code"] == "gov_required"


def test_submit_writes_party_contest_option_and_style(client: TestClient) -> None:
    r = cmd(
        client,
        "SubmitElectionDefinition",
        "gov",
        {
            "items": [
                {
                    "command": "DefineParty",
                    "body": {"abbreviation": "DEM", "name": "Democratic Party"},
                },
                {
                    "command": "DefineContest",
                    "body": {
                        "name": "US Senate",
                        "kind": "candidate_office",
                        "vote_for": 1,
                        "PrimaryPartyIds": ["DEM"],
                        "options": [
                            {
                                "name": "Ada",
                                "party_id": "DEM",
                                "sequence": ["🐴", "🍎"],
                            }
                        ],
                        "style_precincts": ["p1"],
                    },
                },
            ]
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "accepted"
    assert body["item_count"] == 4
    commands = [item["command"] for item in body["items"]]
    assert commands == [
        "DefineParty",
        "DefineContest",
        "DefineOption",
        "AssignStyleContest",
    ]
    live = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    contests = live.json()["body"]["contests"]
    assert [c["name"] for c in contests] == ["US Senate"]
    assert contests[0]["options"][0]["name"] == "Ada"
    styles = client.get(
        "/queries/ListBallotStyles", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    precincts = {s["precinct_id"] for s in styles.json()["body"]["styles"]}
    assert precincts == {"p1"}


def test_submit_does_not_leave_a_partial_graph(client: TestClient) -> None:
    r = cmd(
        client,
        "SubmitElectionDefinition",
        "gov",
        {
            "items": [
                {
                    "command": "DefineContest",
                    "body": {
                        "name": "Mayor",
                        "kind": "candidate_office",
                        "vote_for": 1,
                    },
                },
                {
                    "command": "DefineOption",
                    "body": {
                        "contest_id": "missing-contest",
                        "name": "Dan",
                        "sequence": ["🐴", "🍎"],
                    },
                },
            ]
        },
    )
    assert r.status_code == 400
    assert r.json()["code"] == "no_contest"
    live = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert live.json()["body"]["contests"] == []


def test_submit_rejects_pointer_at_unknown_party(client: TestClient) -> None:
    r = cmd(
        client,
        "SubmitElectionDefinition",
        "gov",
        {
            "items": [
                {
                    "command": "DefineContest",
                    "body": {
                        "name": "Mayor",
                        "kind": "candidate_office",
                        "PrimaryPartyIds": ["DEM"],
                    },
                }
            ]
        },
    )
    assert r.status_code == 400
    assert r.json()["code"] == "no_party"
    live = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert live.json()["body"]["contests"] == []


def test_submit_can_point_at_objects_in_the_same_payload(client: TestClient) -> None:
    cid = "019b0000-0000-7000-8000-000000000001"
    r = cmd(
        client,
        "SubmitElectionDefinition",
        "gov",
        {
            "items": [
                {
                    "command": "DefineParty",
                    "body": {"abbreviation": "NAV", "name": "Non-affiliated"},
                },
                {
                    "command": "DefineContest",
                    "body": {"id": cid, "name": "Judge", "kind": "candidate_office"},
                },
                {
                    "command": "DefineOption",
                    "body": {
                        "contest_id": cid,
                        "name": "Pat",
                        "party_id": "NAV",
                        "sequence": ["🌲", "🦉"],
                    },
                },
            ]
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["items"][1]["contest_id"] == cid


def test_leaf_define_still_works(client: TestClient) -> None:
    mayor = commit_cmd(
        client,
        "DefineContest",
        {"name": "Mayor", "kind": "candidate_office", "vote_for": 1},
    )["contest_id"]
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": mayor,
            "name": "Dan Sullivan",
            "sequence": ["🐴", "🍎"],
        },
    )
    live = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert live.json()["body"]["contests"][0]["name"] == "Mayor"


def test_leaf_define_option_may_omit_sequence(client: TestClient) -> None:
    mayor = commit_cmd(
        client,
        "DefineContest",
        {"name": "Mayor", "kind": "candidate_office", "vote_for": 1},
    )["contest_id"]
    commit_cmd(
        client,
        "DefineOption",
        {"contest_id": mayor, "name": "Ada Lovelace"},
    )
    live = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert live.json()["body"]["contests"][0]["options"][0]["name"] == "Ada Lovelace"
