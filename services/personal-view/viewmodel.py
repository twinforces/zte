"""PersonalStatus ViewModel (Python test vector).

Why a ViewModel: widgets must not invent ACK copy from PII fields.
Ordinary view is you-voted-we-got-it. Names, marks, E, U, checksum stay off
this screen. Canary glass is screen_from_canary_page.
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


CANARY_GREETING = (
    "Greetings Patriot, thank you for volunteering to vote in public. "
    "Here is your ballot"
)
CANARY_PII = ("family_name", "given_name", "C", "coupon_c", "envelope_secret")


def screen_from_canary_page(body: dict | None) -> dict:
    """Public canary glass after reveal. Occupancy record, not a civil name."""
    if not body or body.get("@type") != "ZTE.CanaryPage":
        return {"error": "not_a_canary_page"}
    for key in CANARY_PII:
        if key in body:
            return {"error": "pii_leak", "field": key}
    recorded = body.get("recorded")
    if not isinstance(recorded, list) or not recorded:
        return {"error": "missing_record"}
    contests: list[dict] = []
    index: dict[str, int] = {}
    for item in recorded:
        if not isinstance(item, dict):
            return {"error": "bad_record"}
        contest = item.get("contest")
        option = item.get("option")
        state = item.get("state")
        if not contest or not option or state not in ("mark", "no_mark"):
            return {"error": "bad_record"}
        if contest not in index:
            index[contest] = len(contests)
            contests.append({"name": contest, "options": []})
        contests[index[contest]]["options"].append(
            {"name": option, "marked": state == "mark"}
        )
    return {
        "greeting": CANARY_GREETING,
        "revealed_at": body.get("revealed_at"),
        "contests": contests,
        "image_asset": body.get("image_asset"),
    }
