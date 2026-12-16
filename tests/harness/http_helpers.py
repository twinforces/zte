"""Shared HTTP helpers for registration harness tests."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient


def meta(actor: str, key: str | None = None) -> dict:
    return {
        "@type": "ZTE.CommandMeta",
        "idempotency_key": key or str(uuid.uuid4()),
        "issued_at": "2026-12-15T20:00:00Z",
        "actor_key_id": actor,
    }


def cmd(client: TestClient, name: str, actor: str, body: dict, key: str | None = None):
    return client.post(
        f"/commands/{name}",
        json={"meta": meta(actor, key), "body": body},
    )


def commit_register(
    client: TestClient, given: str, family: str, precinct: str = "p1"
) -> str:
    r = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": given,
            "family_name": family,
            "precinct_id": precinct,
        },
    )
    assert r.status_code == 200, r.text
    pid = r.json()["proposal_id"]
    assert r.json()["status"] == "pending"
    r2 = cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    assert r2.json()["status"] == "pending"
    r3 = cmd(client, "EndorsePending", "party-b", {"proposal_id": pid})
    assert r3.status_code == 200, r3.text
    assert r3.json()["status"] == "accepted"
    return r3.json()["voter_id"]


def commit_cmd(client: TestClient, name: str, body: dict) -> dict:
    r = cmd(client, name, "gov", body)
    assert r.status_code == 200, r.text
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    r3 = cmd(client, "EndorsePending", "party-b", {"proposal_id": pid})
    assert r3.status_code == 200, r3.text
    assert r3.json()["status"] == "accepted"
    return r3.json()
