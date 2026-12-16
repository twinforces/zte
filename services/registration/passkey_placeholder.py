"""Platform passkey PLACEHOLDER.

This is not production official auth. Signatures are NOT verified.
Synced iCloud/Google vaults are not FIPS 201 PIV / NSA-evaluated tokens.
Ordinary voters must never see this ceremony.
"""

from __future__ import annotations

import base64
import json
import secrets
from typing import Any

from ledger import utc_now

PASSKEY_DISCLAIMERS = [
    "PLACEHOLDER. This is not FIPS 201 Personal Identity Verification (PIV).",
    "PLACEHOLDER. WebAuthn assertion signatures are NOT verified in this stub.",
    "PLACEHOLDER. Not a voter login. Ordinary personal view stays ACK-only.",
    "PLACEHOLDER. Does not replace NSA-evaluated hardware for high-assurance writers.",
    "PLACEHOLDER. Platform-synced passkeys (iCloud Keychain, Google Password Manager) are a different threat model than a FIPS token.",
    "PLACEHOLDER. This is not the W3C Digital Credentials API (mDL). Do not mix them.",
    "PLACEHOLDER. Enrollment of a real writer key remains 3-of-5 PIV. This only binds a credential id to an already enrolled seat for local demo.",
]


def disclaimers() -> list[str]:
    return list(PASSKEY_DISCLAIMERS)


def b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def issue_challenge(ledger: Any) -> dict:
    raw = secrets.token_bytes(32)
    challenge = b64url_encode(raw)
    ledger.con.execute(
        "INSERT INTO passkey_challenges (challenge, created_at) VALUES (?, ?)",
        [challenge, utc_now()],
    )
    return {
        "placeholder": True,
        "signature_verified": False,
        "disclaimers": disclaimers(),
        "challenge": challenge,
        "timeout_ms": 60_000,
        "rp": {"id": "localhost", "name": "ZTE passkey PLACEHOLDER — not PIV"},
        "user_verification": "preferred",
        "resident_key": "preferred",
        "pub_key_cred_params": [{"type": "public-key", "alg": -7}],
        "attestation": "none",
        "note": "rp.id is localhost for the Vite/FastAPI demo. Real RPs use a domain plus Associated Domains / Digital Asset Links.",
    }


def _client_data(body: dict) -> dict:
    raw = body.get("client_data_json") or ""
    if body.get("client_data_json_b64"):
        raw = b64url_decode(body["client_data_json_b64"]).decode("utf-8")
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("client_data_json must be an object")
    return data


def consume_challenge(ledger: Any, client_data: dict) -> str:
    challenge = client_data.get("challenge")
    if not challenge or not isinstance(challenge, str):
        raise ValueError("clientDataJSON.challenge missing")
    row = ledger.con.execute(
        "SELECT challenge FROM passkey_challenges WHERE challenge = ?",
        [challenge],
    ).fetchone()
    if not row:
        raise ValueError("unknown or spent challenge")
    ledger.con.execute(
        "DELETE FROM passkey_challenges WHERE challenge = ?", [challenge]
    )
    return challenge


def bind_credential(ledger: Any, credential_id: str, key_id: str) -> str:
    ledger.con.execute(
        """
        INSERT INTO passkey_placeholder (credential_id, key_id, created_at)
        VALUES (?, ?, ?)
        """,
        [credential_id, key_id, utc_now()],
    )
    return ledger.append_fact(
        "ZTE.PasskeyPlaceholderBound",
        {
            "@type": "ZTE.PasskeyPlaceholderBound",
            "placeholder": True,
            "disclaimers": disclaimers(),
            "credential_id": credential_id,
            "key_id": key_id,
            "signature_verified": False,
        },
    )


def unlock_credential(ledger: Any, credential_id: str) -> str:
    row = ledger.con.execute(
        "SELECT key_id FROM passkey_placeholder WHERE credential_id = ?",
        [credential_id],
    ).fetchone()
    if not row:
        raise KeyError("unknown credential")
    return row[0]
