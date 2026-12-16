"""Candidates, initiatives, and propositions are election definition, not VRI."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd, commit_cmd, commit_register


def test_register_candidate_is_not_a_roll_command(client: TestClient) -> None:
    r = cmd(client, "RegisterCandidate", "gov", {"name": "Dan"})
    assert r.status_code == 404


def test_define_contest_needs_three_of_five(client: TestClient) -> None:
    r = cmd(
        client,
        "DefineContest",
        "gov",
        {"name": "Mayor", "kind": "candidate_office", "vote_for": 1},
    )
    assert r.json()["status"] == "pending"
    listed = client.get("/queries/ListContests")
    assert listed.status_code == 401
    empty = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert empty.json()["body"]["contests"] == []


def test_candidate_and_proposition_layout(client: TestClient) -> None:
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
            "party_id": "a",
            "sequence": ["🦊", "💀"],
        },
    )
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": mayor,
            "name": "Ada Lovelace",
            "party_id": "a",
            "sequence": ["🦊", "🎃"],
        },
    )
    prop = commit_cmd(
        client,
        "DefineContest",
        {"name": "Measure A parks", "kind": "proposition", "vote_for": 1},
    )["contest_id"]
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": prop,
            "name": "Yes",
            "party_id": "measure",
            "sequence": ["🔑", "🏁"],
        },
    )
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": prop,
            "name": "No",
            "party_id": "measure",
            "sequence": ["🔑", "🚂"],
        },
    )
    listed = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    kinds = {c["kind"] for c in listed.json()["body"]["contests"]}
    assert kinds == {"candidate_office", "proposition"}
    preview = client.get(
        "/queries/BallotFacePreview",
        params={"printed_code": "U-ADMIN-1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert preview.status_code == 200, preview.text
    face = preview.json()["body"]
    assert face["@type"] == "ZTE.BallotFace"
    assert face["printed_code"] == "U-ADMIN-1"
    names = {r["option_id"] for r in face["selection_regions"]}
    assert len(names) == 4
    # Voter roll is a different ledger table.
    commit_register(client, "Ada", "Lovelace")
    voters = client.get("/queries/PublicAggregates").json()["body"]
    assert voters["active_count"] == 1


def test_option_requires_accepted_contest(client: TestClient) -> None:
    r = cmd(
        client,
        "DefineOption",
        "gov",
        {
            "contest_id": "nope",
            "name": "Yes",
            "sequence": ["🦊", "💀"],
        },
    )
    assert r.status_code == 400
    assert r.json()["code"] == "no_contest"


def test_soft_delete_contest_drops_preview(client: TestClient) -> None:
    cid = commit_cmd(
        client,
        "DefineContest",
        {"name": "Initiative 1", "kind": "initiative", "vote_for": 1},
    )["contest_id"]
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": cid,
            "name": "Yes",
            "party_id": "measure",
            "sequence": ["🍕", "💀"],
        },
    )
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": cid,
            "name": "No",
            "party_id": "measure",
            "sequence": ["🍕", "🎃"],
        },
    )
    commit_cmd(client, "SoftDeleteContest", {"record_id": cid})
    preview = client.get(
        "/queries/BallotFacePreview",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert preview.json()["body"]["selection_regions"] == []
