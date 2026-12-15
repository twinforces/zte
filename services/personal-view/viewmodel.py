"""PersonalStatus ViewModel (Python test vector).

Why a ViewModel: widgets must not invent ACK copy from PII fields.
Ordinary view is you-voted-we-got-it. Names, marks, E, U, checksum stay off
this screen. Canary richer view is a later slice.
"""

from __future__ import annotations

ACK_ALLOWED = ("@type", "kind", "at", "note")
ACK_FORBIDDEN = (
    "family_name",
    "given_name",
    "marks",
    "ballot_id",
    "checksum_id",
    "E",
    "U",
    "envelope_secret",
    "printed_code",
)


def screen_from_personal_status(body: dict | None) -> dict:
    if not body or body.get("@type") != "ZTE.PersonalViewAck":
        return {"error": "not_an_ack"}
    for key in ACK_FORBIDDEN:
        if key in body:
            return {"error": "pii_leak", "field": key}
    kind = body.get("kind")
    if kind == "participation":
        headline = "You voted. We got it."
    elif kind == "provisional":
        headline = "Provisional. We got it."
    else:
        return {"error": "unknown_kind"}
    return {
        "headline": headline,
        "at": body.get("at"),
        "note": body.get("note"),
    }


def public_board(aggregates: dict, last: list, first: list) -> dict:
    """Public /public: counts and frequencies only. No voter ids."""
    return {
        "active_count": aggregates.get("active_count"),
        "removed_count": aggregates.get("removed_count"),
        "cutoff_at": aggregates.get("cutoff_at"),
        "last_names": last,
        "first_names": first,
    }
