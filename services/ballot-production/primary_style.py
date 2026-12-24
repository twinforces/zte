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


PARTY_LABEL = {"all": "All voters", "DEM": "Democrat", "REP": "Republican", "NAV": "Non-affiliated"}
SECTION_GROUP = {
    "federal offices": "Federal offices",
    "federal": "Federal offices",
    "partisan state offices": "Partisan state offices",
    "statewide partisan": "Partisan state offices",
    "nonpartisan state offices": "Nonpartisan state offices",
    "statewide nonpartisan": "Nonpartisan state offices",
    "county offices": "County offices",
    "city offices": "City offices",
    "district offices": "District offices",
}
COUNTY_NAMES = frozenset({"lane", "lane county"})


def contest_location(contest: dict) -> str:
    name = contest.get("name") or ""
    if name.lower().startswith("precinct committee person"):
        return "Precinct committee person"
    loc = (contest.get("group") or contest.get("jurisdiction") or "").strip()
    if loc and not loc.isdigit():
        return loc
    section = (contest.get("section") or "").strip()
    if section:
        low = section.lower()
        if low in {"federal", "federal offices"}:
            return "Federal offices"
        if "nonpartisan" in low:
            return "Nonpartisan offices"
        if "partisan" in low:
            return "Partisan state offices"
        if "county" in low:
            return "County offices"
        if "city" in low:
            return "City offices"
        return section
    return "County-wide"


def ballot_group(contest: dict) -> str | None:
    """Section band on the face (Federal offices, …). Not the county name Lane."""
    name = contest.get("name") or ""
    if name.lower().startswith("precinct committee person"):
        return "Precinct committee person"
    loc = (contest.get("jurisdiction") or contest.get("group") or "").strip()
    if loc.lower().startswith("city of") or loc.lower().startswith("city "):
        return "City offices"
    section = (contest.get("section") or "").strip()
    if section:
        low = section.lower()
        if low in SECTION_GROUP:
            return SECTION_GROUP[low]
        if "jud" in low and "nonpartisan" in low:
            return "Nonpartisan state judiciary"
        if "nonpartisan" in low:
            return "Nonpartisan state offices"
        if "partisan" in low:
            return "Partisan state offices"
        return section
    if loc.lower() in SECTION_GROUP:
        return SECTION_GROUP[loc.lower()]
    if loc.lower() in COUNTY_NAMES:
        return "County offices"
    if loc and not loc.isdigit():
        return loc
    existing = (contest.get("group") or "").strip()
    if existing.lower() in COUNTY_NAMES:
        return "County offices"
    if existing and not existing.isdigit():
        return existing
    return None


def contest_party_key(contest: dict) -> str:
    ids = list(contest.get("PrimaryPartyIds") or [])
    if not ids:
        party = contest.get("primary_party")
        if party:
            low = str(party).lower()
            if "democrat" in low:
                ids = ["DEM"]
            elif "republican" in low:
                ids = ["REP"]
    if not ids:
        return "all"
    return ",".join(str(p).strip().upper() for p in ids)


def contest_party_label(key: str) -> str:
    return PARTY_LABEL.get(key, key)


def group_contests(contests: list[dict]) -> list[dict]:
    """Nest catalog rows: location → party (when a closed primary splits them)."""
    buckets: dict[str, dict[str, list[dict]]] = {}
    order: list[str] = []
    for c in contests:
        loc = contest_location(c)
        if loc not in buckets:
            buckets[loc] = {}
            order.append(loc)
        pk = contest_party_key(c)
        buckets[loc].setdefault(pk, []).append(c)

    def loc_rank(name: str) -> tuple[int, str]:
        if name == "County-wide":
            return (0, name)
        if name.lower().startswith("precinct committee"):
            return (2, name)
        return (1, name)

    def party_rank(key: str) -> tuple[int, str]:
        known = {"all": 0, "DEM": 1, "REP": 2, "NAV": 3}
        return (known.get(key, 9), key)

    out = []
    for loc in sorted(order, key=loc_rank):
        parties = buckets[loc]
        party_rows = []
        for pk in sorted(parties, key=party_rank):
            party_rows.append(
                {
                    "party": pk,
                    "label": contest_party_label(pk),
                    "contests": parties[pk],
                }
            )
        out.append(
            {
                "location": loc,
                "parties": party_rows,
                "count": sum(len(p["contests"]) for p in party_rows),
            }
        )
    return out
