"""Config probe: detect drift, wait for an enrolled sign-off.

Facts are allowlisted strings (sysDescr-shaped). SNMP GET is a later adapter.
Unsigned observed never becomes the baseline. SET is refused here too.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

ALLOWED_KEYS = (
    "sysDescr",
    "sysObjectID",
    "firmware",
    "product",
    "manufacturer",
    "model",
    "version",
    "platform",
    "serial",
    "location",
    "owner",
    "runtime",
    "ledger",
    "fabric_version",
    "source_sha256",
    "binary_sha256",
    "png_sha256",
)

ACCEPT = "accept"
REFUSE = "refuse"


def canonical_facts(raw: dict | None) -> dict[str, str]:
    out: dict[str, str] = {}
    src = raw or {}
    for key in ALLOWED_KEYS:
        if key not in src:
            continue
        val = src.get(key)
        if val is None:
            continue
        text = str(val).strip()
        if text:
            out[key] = text
    return out


def config_sha256(facts: dict | None) -> str:
    body = canonical_facts(facts)
    blob = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def changed_keys(expected: dict | None, observed: dict | None) -> list[str]:
    a = canonical_facts(expected)
    b = canonical_facts(observed)
    keys = sorted(set(a) | set(b))
    return [k for k in keys if a.get(k) != b.get(k)]


def probe_config(
    expected: dict | None,
    observed: dict | None,
    *,
    device_id: str,
    probed_at: str,
) -> dict[str, Any]:
    did = str(device_id or "").strip()
    if not did:
        raise ValueError("missing_device|device_id required")
    exp = canonical_facts(expected)
    obs = canonical_facts(observed)
    exp_h = config_sha256(exp)
    obs_h = config_sha256(obs)
    row: dict[str, Any] = {
        "@type": "ZTE.ConfigProbe",
        "device_id": did,
        "expected_sha256": exp_h,
        "observed_sha256": obs_h,
        "expected": exp,
        "observed": obs,
        "probed_at": probed_at,
        "status": "matched",
        "disagreement": None,
        "sign_off": None,
    }
    if exp_h == obs_h:
        return row
    keys = changed_keys(exp, obs)
    row["status"] = "disagreed"
    row["disagreement"] = {
        "@type": "ZTE.ConfigDisagreement",
        "device_id": did,
        "expected_sha256": exp_h,
        "observed_sha256": obs_h,
        "changed_keys": keys,
        "summary": "config changed; wait for an enrolled sign-off",
        "detected_at": probed_at,
    }
    return row


def sign_config_change(
    row: dict,
    *,
    actor_key_id: str,
    decision: str,
    signed_at: str,
) -> dict[str, Any]:
    actor = str(actor_key_id or "").strip()
    if not actor:
        raise ValueError("missing_actor|meta.actor_key_id required")
    choice = str(decision or "").strip().casefold()
    if choice not in (ACCEPT, REFUSE):
        raise ValueError("bad_decision|accept or refuse")
    if row.get("sign_off"):
        raise ValueError("already_signed|config change already has a sign-off")
    if row.get("status") == "matched":
        raise ValueError("no_change|matched probe does not need sign-off")
    stamp = signed_at
    row = dict(row)
    row["sign_off"] = {
        "@type": "ZTE.ConfigSignOff",
        "actor_key_id": actor,
        "decision": choice,
        "signed_at": stamp,
        "previous_expected_sha256": row.get("expected_sha256"),
        "observed_sha256": row.get("observed_sha256"),
    }
    if choice == REFUSE:
        row["status"] = "refused"
        return row
    # Accept records a new baseline. History stays on sign_off.
    row["status"] = "accepted"
    row["expected"] = dict(row.get("observed") or {})
    row["expected_sha256"] = row.get("observed_sha256")
    row["disagreement"] = None
    return row
