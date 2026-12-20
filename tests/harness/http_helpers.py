"""Shared HTTP helpers for registration harness tests."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient


def meta(actor: str, key: str | None = None, why: str | None = None) -> dict:
    out = {
        "@type": "ZTE.CommandMeta",
        "idempotency_key": key or str(uuid.uuid4()),
        "issued_at": "2026-12-15T20:00:00Z",
        "actor_key_id": actor,
    }
    if why:
        out["why"] = why
    return out


def cmd(
    client: TestClient,
    name: str,
    actor: str,
    body: dict,
    key: str | None = None,
    why: str | None = None,
):
    return client.post(
        f"/commands/{name}",
        json={"meta": meta(actor, key, why=why), "body": body},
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


def commit_cmd(
    client: TestClient, name: str, body: dict, why: str | None = None
) -> dict:
    """Election definition: government clerk, one command, live immediately."""
    r = cmd(client, name, "gov", body, why=why)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "accepted"
    return r.json()
