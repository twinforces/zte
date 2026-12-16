"""Passkey PLACEHOLDER: bind credential_id to a seat. Signatures are NOT verified."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from http_helpers import cmd
from passkey_placeholder import PASSKEY_DISCLAIMERS


def _client_json(challenge: str, ceremony: str) -> str:
    return json.dumps(
        {
            "type": ceremony,
            "challenge": challenge,
            "origin": "http://localhost:5173",
        }
    )


def test_challenge_is_placeholder_with_disclaimers(client: TestClient) -> None:
    r = cmd(client, "BeginPasskeyChallenge", "gov", {})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["placeholder"] is True
    assert body["signature_verified"] is False
    assert body["disclaimers"] == PASSKEY_DISCLAIMERS
    for line in body["disclaimers"]:
        assert line.startswith("PLACEHOLDER.")
    assert body["challenge"]
    assert body["rp"]["id"] == "localhost"


def test_register_requires_enrolled_seat(client: TestClient) -> None:
    ch = cmd(client, "BeginPasskeyChallenge", "nobody", {}).json()["challenge"]
    r = cmd(
        client,
        "FinishPasskeyRegister",
        "nobody",
        {
            "credential_id": "cred-a",
            "client_data_json": _client_json(ch, "webauthn.create"),
        },
    )
    assert r.status_code == 401
    assert r.json()["code"] == "unknown_actor"


def test_bind_and_unlock_does_not_verify_signature(client: TestClient) -> None:
    ch = cmd(client, "BeginPasskeyChallenge", "gov", {}).json()["challenge"]
    bound = cmd(
        client,
        "FinishPasskeyRegister",
        "gov",
        {
            "credential_id": "cred-gov",
            "client_data_json": _client_json(ch, "webauthn.create"),
        },
    )
    assert bound.status_code == 200, bound.text
    assert bound.json()["placeholder"] is True
    assert bound.json()["signature_verified"] is False
    assert bound.json()["key_id"] == "gov"
    assert bound.json()["disclaimers"] == PASSKEY_DISCLAIMERS

    ch2 = cmd(client, "BeginPasskeyChallenge", "auditor", {}).json()["challenge"]
    unlocked = cmd(
        client,
        "FinishPasskeyUnlock",
        "auditor",
        {
            "credential_id": "cred-gov",
            "client_data_json": _client_json(ch2, "webauthn.get"),
        },
    )
    assert unlocked.status_code == 200, unlocked.text
    assert unlocked.json()["placeholder"] is True
    assert unlocked.json()["signature_verified"] is False
    assert unlocked.json()["actor_key_id"] == "gov"


def test_spent_challenge_cannot_be_reused(client: TestClient) -> None:
    ch = cmd(client, "BeginPasskeyChallenge", "gov", {}).json()["challenge"]
    payload = {
        "credential_id": "cred-once",
        "client_data_json": _client_json(ch, "webauthn.create"),
    }
    assert cmd(client, "FinishPasskeyRegister", "gov", payload).status_code == 200
    again = cmd(client, "FinishPasskeyRegister", "gov", payload)
    assert again.status_code == 400
    assert again.json()["code"] == "bad_client_data"


def test_duplicate_credential_is_conflict(client: TestClient) -> None:
    ch = cmd(client, "BeginPasskeyChallenge", "gov", {}).json()["challenge"]
    first = cmd(
        client,
        "FinishPasskeyRegister",
        "gov",
        {
            "credential_id": "same-cred",
            "client_data_json": _client_json(ch, "webauthn.create"),
        },
    )
    assert first.status_code == 200
    ch2 = cmd(client, "BeginPasskeyChallenge", "party-a", {}).json()["challenge"]
    dup = cmd(
        client,
        "FinishPasskeyRegister",
        "party-a",
        {
            "credential_id": "same-cred",
            "client_data_json": _client_json(ch2, "webauthn.create"),
        },
    )
    assert dup.status_code == 409


def test_unknown_credential_unlock_is_unauthorized(client: TestClient) -> None:
    ch = cmd(client, "BeginPasskeyChallenge", "gov", {}).json()["challenge"]
    r = cmd(
        client,
        "FinishPasskeyUnlock",
        "gov",
        {
            "credential_id": "never-bound",
            "client_data_json": _client_json(ch, "webauthn.get"),
        },
    )
    assert r.status_code == 401
    assert r.json()["code"] == "unknown_passkey"


def test_wrong_ceremony_is_rejected(client: TestClient) -> None:
    ch = cmd(client, "BeginPasskeyChallenge", "gov", {}).json()["challenge"]
    r = cmd(
        client,
        "FinishPasskeyRegister",
        "gov",
        {
            "credential_id": "cred-wrong",
            "client_data_json": _client_json(ch, "webauthn.get"),
        },
    )
    assert r.status_code == 400
    assert r.json()["code"] == "wrong_ceremony"


def test_placeholder_is_not_voter_login(client: TestClient) -> None:
    status = client.get("/queries/PersonalStatus?id=no-such")
    assert status.status_code == 404
    public = client.get("/queries/PublicAggregates")
    assert public.status_code == 200
    assert "credential_id" not in public.text
    assert "passkey" not in public.text.lower()
