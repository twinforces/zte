"""Mail envelope signature review and cure.

Oregon VBM (SOS manual 03/2024, ORS 254.431): envelope vs registration
specimen, not ovals. Obvious match may be one official. A signature with
a distinctive dissimilarity needs at least two different county elections
officials before accept or reject. Counties staff that second look as a
bipartisan team (Yamhill observer guide; Lane T1 then T2). Challenged
voters have 21 days after the election to cure. This module is that desk,
not NVRA registration 3-of-5.
"""

from __future__ import annotations

import json
from pathlib import Path

MATRIX_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "contracts" / "command-matrix.json"
)

MATCH = "match"
MISMATCH = "mismatch"
UNSIGNED = "unsigned"
OUTCOMES = frozenset({MATCH, MISMATCH, UNSIGNED})


def cure_policy() -> dict:
    raw = json.loads(MATRIX_PATH.read_text())
    policy = dict(
        raw.get("cure_policy")
        or {
            "@type": "ZTE.CurePolicy",
            "mismatch_reviewers": 2,
            "distinct_keys": True,
            "distinct_parties": True,
            "cure_days_after_election": 21,
        }
    )
    policy.setdefault("@type", "ZTE.CurePolicy")
    return policy


def empty_envelope(person_id: str, printed_code: str, received_at: str) -> dict:
    return {
        "@type": "ZTE.MailEnvelope",
        "person_id": person_id,
        "printed_code": printed_code,
        "received_at": received_at,
        "status": "received",
        "reviews": [],
        "notice_at": None,
        "cure_at": None,
    }


def _party_of(review: dict) -> str:
    return str(review.get("party_id") or "").strip()


def apply_review(env: dict, review: dict, policy: dict | None = None) -> dict:
    """Append a tier review. Mutates env. Raises ValueError with code|message."""
    pol = policy or cure_policy()
    outcome = str(review.get("outcome") or "").strip()
    if outcome not in OUTCOMES:
        raise ValueError("bad_outcome|outcome must be match, mismatch, or unsigned")
    actor = str(review.get("actor_key_id") or "").strip()
    if not actor:
        raise ValueError("missing_actor|meta.actor_key_id required")
    party = _party_of(review)
    if not party:
        raise ValueError("missing_party|body.party_id required (reviewer affiliation)")
    if env.get("status") == "accepted":
        raise ValueError("already_accepted|envelope already accepted")
    reviews = list(env.get("reviews") or [])
    tier = int(review.get("tier") or 0)
    if outcome == MATCH and not reviews:
        env["reviews"] = [
            {**review, "actor_key_id": actor, "party_id": party, "tier": 1}
        ]
        env["status"] = "accepted"
        return env
    if outcome in {MISMATCH, UNSIGNED} and not reviews:
        env["reviews"] = [
            {**review, "actor_key_id": actor, "party_id": party, "tier": 1}
        ]
        env["status"] = "needs_tier2"
        return env
    if env.get("status") != "needs_tier2":
        raise ValueError("not_tier2|tier 2 is only after a first mismatch or unsigned")
    if tier not in {0, 2}:
        raise ValueError("bad_tier|second look is tier 2")
    first = reviews[0]
    if pol.get("distinct_keys") and actor == str(first.get("actor_key_id") or ""):
        raise ValueError("same_key|second look must be a different official")
    if pol.get("distinct_parties") and party == _party_of(first):
        raise ValueError("same_party|second look must be a different party")
    env["reviews"] = reviews + [
        {**review, "actor_key_id": actor, "party_id": party, "tier": 2}
    ]
    if outcome == MATCH:
        env["status"] = "accepted"
    else:
        env["status"] = "challenged"
    return env


def record_notice(env: dict, at: str) -> dict:
    if env.get("status") != "challenged":
        raise ValueError("not_challenged|send a cure notice after tier 2 mismatch")
    env["notice_at"] = at
    env["status"] = "notice_sent"
    return env


def record_cure(env: dict, at: str) -> dict:
    if env.get("status") not in {"challenged", "notice_sent"}:
        raise ValueError("no_challenge|cure follows a challenged envelope")
    env["cure_at"] = at
    env["status"] = "cure_received"
    return env


def accept_after_cure(env: dict, actor: str, party_id: str, at: str) -> dict:
    if env.get("status") != "cure_received":
        raise ValueError("no_cure|accept after the voter returns the cure")
    actor = str(actor or "").strip()
    party_id = str(party_id or "").strip()
    if not actor or not party_id:
        raise ValueError("missing_actor|actor_key_id and party_id required")
    env["accepted_by"] = {"actor_key_id": actor, "party_id": party_id, "at": at}
    env["status"] = "accepted"
    return env


def envelope_accepted(env: dict | None) -> bool:
    return bool(env) and env.get("status") == "accepted"
