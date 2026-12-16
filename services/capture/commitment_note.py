"""Tell registration an image commitment exists so canary reveal can open.

Capture owns CommitImagePair. Registration owns RevealCanary. The note is the
same lab command as before; live capture posts it. A down registration must
not unwind the camera pair: paper still committed, canary page waits.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Callable
from typing import Any

import httpx

from hopper import utc_now

NoteFn = Callable[[str], dict[str, Any]]


def http_note_commitment(base_url: str, actor: str = "gov") -> NoteFn:
    """POST /commands/NoteImageCommitment on the registration service."""

    def note(printed_code: str) -> dict[str, Any]:
        r = httpx.post(
            f"{base_url.rstrip('/')}/commands/NoteImageCommitment",
            json={
                "meta": {
                    "@type": "ZTE.CommandMeta",
                    "idempotency_key": str(uuid.uuid4()),
                    "issued_at": utc_now(),
                    "actor_key_id": actor,
                },
                "body": {"printed_code": printed_code},
            },
            timeout=10.0,
        )
        out: dict[str, Any] = {"ok": r.status_code == 200, "status": r.status_code}
        try:
            out["body"] = r.json()
        except Exception:
            out["text"] = r.text[:500]
        return out

    return note


def from_env() -> NoteFn | None:
    url = os.environ.get("ZTE_REG", "").strip()
    if not url:
        return None
    actor = os.environ.get("ZTE_REG_ACTOR", "gov").strip() or "gov"
    return http_note_commitment(url, actor)


def apply_note(note_fn: NoteFn | None, out: dict[str, Any]) -> dict[str, Any]:
    """After a successful pair, record U. Mismatch and missing fn are no-ops."""
    if not out.get("ok") or note_fn is None:
        return out
    wire = (out.get("body") or {}).get("wire") or {}
    printed = wire.get("ballot_id") or (out.get("body") or {}).get("pair_id")
    if not printed:
        out["commitment_note"] = {"ok": False, "error": "missing_u"}
        return out
    try:
        out["commitment_note"] = note_fn(str(printed))
    except Exception as e:
        out["commitment_note"] = {"ok": False, "error": str(e)}
    return out
