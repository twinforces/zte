"""HTTP contract tests for registration slice 1.

Why these cases: mass patterned roll attacks show on frequencies; one key
cannot write the roll; hard-delete must not exist; cutoff must not silently
rewrite the precinct pollbook.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(":memory:"))


def _meta(actor: str, key: str | None = None) -> dict:
    return {
        "@type": "ZTE.CommandMeta",
        "idempotency_key": key or str(uuid.uuid4()),
        "issued_at": "2026-12-15T20:00:00Z",
        "actor_key_id": actor,
    }


def _cmd(client: TestClient, name: str, actor: str, body: dict, key: str | None = None):
    return client.post(
        f"/commands/{name}",
        json={"meta": _meta(actor, key), "body": body},
    )


def _commit_register(client: TestClient, given: str, family: str, precinct: str = "p1") -> str:
    r = _cmd(
        client,
        "RegisterVoter",
        "gov",
        {"@type": "ZTE.RegisterVoter", "given_name": given, "family_name": family, "precinct_id": precinct},
    )
    assert r.status_code == 200, r.text
    pid = r.json()["proposal_id"]
    assert r.json()["status"] == "pending"
    r2 = _cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    assert r2.json()["status"] == "pending"
    r3 = _cmd(client, "EndorsePending", "party-b", {"proposal_id": pid})
    assert r3.status_code == 200, r3.text
    assert r3.json()["status"] == "accepted"
    return r3.json()["voter_id"]


def test_hard_delete_is_a_bug(client: TestClient) -> None:
    r = _cmd(client, "HardDeleteVoter", "gov", {"record_id": "x"})
    assert r.status_code == 400
    assert r.json()["code"] == "hard_delete_forbidden"


def test_one_seat_cannot_register(client: TestClient) -> None:
    r = _cmd(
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


def test_three_of_five_register_bumps_frequencies(client: TestClient) -> None:
    vid = _commit_register(client, "Ada", "Lovelace")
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


def test_soft_delete_history_and_frequency_drop(client: TestClient) -> None:
    vid = _commit_register(client, "Ada", "Lovelace")
    r = _cmd(
        client,
        "SoftDeleteVoter",
        "gov",
        {"record_id": vid, "reason": "moved"},
    )
    pid = r.json()["proposal_id"]
    _cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    done = _cmd(client, "EndorsePending", "civic", {"proposal_id": pid})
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
    old = _commit_register(client, "Old", "Name")
    r = _cmd(client, "PublishRollCutoff", "gov", {"cutoff_at": "2026-12-15T20:00:01Z"})
    assert r.status_code == 200
    new = _commit_register(client, "New", "Name")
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
