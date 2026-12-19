"""Oregon closed-primary style filter.

Geography (`AssignStyleContest`) puts every race that lives in the precinct
on the style. Affiliation (`PrimaryPartyIds`) then hides the other party's
nominating contests. Unaffiliated voters keep nonpartisan offices and
measures. The November general leaves PrimaryPartyIds empty, so every
assigned contest prints.
"""

from __future__ import annotations

UNAFFILIATED = frozenset(
    {"NAV", "NPA", "UNA", "NP", "NONAFFILIATED", "NON-AFFILIATED"}
)


def contest_visible_to_party(contest: dict, party_id: str | None) -> bool:
    """True when this contest belongs on a ballot for `party_id`.

    Missing or empty PrimaryPartyIds is nonpartisan (or a general). Omitting
    party_id is the clerk catalog: every assigned contest, including both
    major-party nominating races on one proof.
    """
    ids = contest.get("PrimaryPartyIds") or []
    if not ids:
        return True
    if party_id is None:
        return True
    slug = str(party_id).strip().upper()
    if not slug or slug in UNAFFILIATED:
        return False
    return any(slug == str(p).strip().upper() for p in ids)
