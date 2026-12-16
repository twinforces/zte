"""Jurisdiction signature on a sheet QR.

The QR is not a raw U and not a UUIDv7. UUIDv7 embeds a timestamp; a booth
photo would leak mint time even if the bytes are signed. Sheet U stays random
UUIDv4. The signature proves the jurisdiction issue key minted that U on this
style page. Demo is Ed25519, not FIPS 201 PIV.
"""

from __future__ import annotations

import re
from base64 import urlsafe_b64decode, urlsafe_b64encode

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
)

# Compact QR: {U}/p{page}.{urlsafe-sig}  Signature covers U, page, style, geometry.
_SIGNED = re.compile(
    r"^(?P<u>[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})"
    r"/p(?P<page>\d+)\.(?P<sig>[A-Za-z0-9_-]+)$"
)

ISSUE_KEY_ALG = "Ed25519"
ISSUE_KEY_PLACEHOLDER = (
    "PLACEHOLDER. Ballot-issue signatures are Ed25519 in this harness, not FIPS 201 PIV."
)


def new_issue_key() -> Ed25519PrivateKey:
    return Ed25519PrivateKey.generate()


def public_key_raw_hex(key: Ed25519PrivateKey | Ed25519PublicKey) -> str:
    pub = key if isinstance(key, Ed25519PublicKey) else key.public_key()
    return pub.public_bytes(Encoding.Raw, PublicFormat.Raw).hex()


def public_key_from_hex(hex_key: str) -> Ed25519PublicKey:
    return Ed25519PublicKey.from_public_bytes(bytes.fromhex(hex_key))


def issue_message(u: str, page: int, style_id: str, geom_hash: str) -> bytes:
    return f"ZTE.Sheet\n{u}\n{page}\n{style_id}\n{geom_hash}\n".encode()


def _b64(data: bytes) -> str:
    return urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _unb64(text: str) -> bytes:
    pad = "=" * ((4 - len(text) % 4) % 4)
    return urlsafe_b64decode(text + pad)


def sign_sheet_payload(
    key: Ed25519PrivateKey,
    u: str,
    page: int,
    style_id: str,
    geom_hash: str,
) -> str:
    sig = key.sign(issue_message(u, page, style_id, geom_hash))
    return f"{u}/p{page}.{_b64(sig)}"


def parse_sheet_payload(payload: str) -> dict | None:
    m = _SIGNED.match(payload or "")
    if not m:
        return None
    return {
        "printed_code": m.group("u"),
        "page": int(m.group("page")),
        "signature": m.group("sig"),
    }


def verify_sheet_payload(
    payload: str,
    public_key: Ed25519PublicKey,
    style_id: str,
    geom_hash: str,
) -> dict:
    parsed = parse_sheet_payload(payload)
    if not parsed:
        return {"ok": False, "code": "unsigned_or_malformed"}
    try:
        public_key.verify(
            _unb64(parsed["signature"]),
            issue_message(
                parsed["printed_code"], parsed["page"], style_id, geom_hash
            ),
        )
    except (InvalidSignature, ValueError):
        return {"ok": False, "code": "bad_sheet_signature", **parsed}
    return {"ok": True, **parsed}
