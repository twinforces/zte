"""People vs sheets at precinct close.

One person is one successful counted vote. Spoils, voids, walk-aways,
held provisionals, and absentee supersedes are attributed logs. They are
not a second vote. Scanner contest totals are not in either identity.
Mail and door join on person_id. Same printed U twice is stuffing.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PeopleClose:
    """Unique check-in persons, not sheet count.

    A spoil-then-replacement is one successful vote plus a voided *sheet*.
    The person sits in ``successful_votes``, not in ``void_unreplaced``.
    ``checked_in`` is the people universe: door check-ins plus persons
    whose mail sheet was counted (or superseded after a night count).
    """

    checked_in: int
    successful_votes: int
    walkaway: int
    void_unreplaced: int
    provisional_held: int

    @property
    def logged_nonvotes(self) -> int:
        return self.walkaway + self.void_unreplaced + self.provisional_held

    def remainder(self) -> int:
        return self.checked_in - self.successful_votes - self.logged_nonvotes

    def balanced(self) -> bool:
        return self.remainder() == 0


VOID_REASONS = frozenset({"spoil", "void", "fleeing", "absentee_superseded"})
UNCOUNTABLE_REASONS = frozenset(
    {"dual_scan_mismatch", "unreadable", "torn", "damaged", "blank_unprocessable"}
)


def sheet_channel(row: dict) -> str:
    ch = str(row.get("channel") or "precinct").strip()
    return ch if ch else "precinct"


def live_precinct_u(issued: list[dict], voids: list[dict], person_id: str) -> str | None:
    void_u = {str(v.get("printed_code") or "") for v in voids}
    void_u.discard("")
    for row in issued:
        if str(row.get("person_id") or "") != person_id:
            continue
        if sheet_channel(row) != "precinct":
            continue
        u = str(row.get("printed_code") or "")
        if u and u not in void_u:
            return u
    return None


@dataclass(frozen=True)
class SheetClose:
    """EAC-shaped inventory. ``cast_counted`` is unique committed ``U``."""

    supplied: int
    cast_counted: int
    spoiled_or_voided: int
    provisional_held: int
    unused: int
    stuffing_extra: int = 0
    mail_outstanding: int = 0
    uncountable: int = 0

    def remainder(self) -> int:
        accounted = (
            self.cast_counted
            + self.spoiled_or_voided
            + self.provisional_held
            + self.unused
            + self.mail_outstanding
            + self.uncountable
            - self.stuffing_extra
        )
        return self.supplied - accounted

    def balanced(self) -> bool:
        return self.remainder() == 0 and self.stuffing_extra == 0


def precinct_close(
    *,
    check_ins: list[str],
    issued: list[dict],
    walkaways: list[str],
    voids: list[dict],
    provisionals: list[str],
    committed_codes: list[str],
    stuffing_extra: int = 0,
    unused: int = 0,
    uncountable: list[dict] | None = None,
) -> tuple[PeopleClose, SheetClose]:
    """Build people and sheet identities from attributed facts.

    Government labels voids. Software does not auto-void the race.
    A spoil-then-replacement is one successful vote if the new ``U`` committed.
    In-person ``U`` supersedes a counted mail ``U`` for the same person.
    """
    void_u = {str(v.get("printed_code") or "") for v in voids}
    void_u.discard("")
    committed = [str(u) for u in committed_codes if u]
    unique_committed = list(dict.fromkeys(committed))
    counted_u = [u for u in unique_committed if u not in void_u]
    person_for_u = {
        str(row["printed_code"]): str(row["person_id"])
        for row in issued
        if row.get("printed_code") and row.get("person_id")
    }
    successful: set[str] = set()
    for u in counted_u:
        pid = person_for_u.get(u)
        if pid:
            successful.add(pid)
    mail_people = []
    mail_outstanding_u = []
    for row in issued:
        if str(row.get("channel") or "precinct") != "mail":
            continue
        pid = str(row.get("person_id") or "")
        u = str(row.get("printed_code") or "")
        if pid and (pid in successful or u in unique_committed or u in void_u):
            mail_people.append(pid)
        elif u and u not in void_u:
            mail_outstanding_u.append(u)
    checked = list(dict.fromkeys(list(check_ins) + mail_people))
    remaining = [p for p in checked if p not in successful]
    prov = {str(p) for p in provisionals}
    void_persons: set[str] = set()
    for v in voids:
        u = str(v.get("printed_code") or "")
        pid = person_for_u.get(u)
        if pid and pid not in successful:
            void_persons.add(pid)
    walk = {str(p) for p in walkaways}
    provisional_held = [p for p in remaining if p in prov]
    rest = [p for p in remaining if p not in prov]
    void_unreplaced = [p for p in rest if p in void_persons]
    rest = [p for p in rest if p not in void_persons]
    walkaway = [p for p in rest if p in walk]
    people = PeopleClose(
        checked_in=len(checked),
        successful_votes=len(successful),
        walkaway=len(walkaway),
        void_unreplaced=len(void_unreplaced),
        provisional_held=len(provisional_held),
    )
    sheets = SheetClose(
        supplied=len(issued),
        cast_counted=len(counted_u),
        spoiled_or_voided=len(void_u),
        provisional_held=len(prov),
        unused=unused,
        stuffing_extra=stuffing_extra,
        mail_outstanding=len(list(dict.fromkeys(mail_outstanding_u))),
        uncountable=len(
            {
                str(r.get("printed_code") or r.get("pair_id") or "")
                for r in (uncountable or [])
                if str(r.get("printed_code") or r.get("pair_id") or "")
            }
        ),
    )
    return people, sheets


def ballot_counts(
    people: PeopleClose, sheets: SheetClose, gp_unit_id: str = "precinct"
) -> list[dict]:
    """ERR canvass buckets from door facts. Not scanner contest totals."""
    gid = gp_unit_id or "precinct"
    return [
        {
            "@type": "ElectionResults.BallotCounts",
            "GpUnitId": gid,
            "Type": "total",
            "BallotsCast": sheets.cast_counted,
        },
        {
            "@type": "ElectionResults.BallotCounts",
            "GpUnitId": gid,
            "Type": "election-day",
            "BallotsCast": people.successful_votes,
        },
        {
            "@type": "ElectionResults.BallotCounts",
            "GpUnitId": gid,
            "Type": "absentee-mail",
            "BallotsOutstanding": sheets.mail_outstanding,
        },
        {
            "@type": "ElectionResults.BallotCounts",
            "GpUnitId": gid,
            "Type": "provisional",
            "BallotsCast": people.provisional_held,
        },
    ]


def close_json(
    people: PeopleClose, sheets: SheetClose, gp_unit_id: str = "precinct"
) -> dict:
    return {
        "@type": "ZTE.PrecinctClose",
        "BallotCounts": ballot_counts(people, sheets, gp_unit_id),
        "people": {
            "checked_in": people.checked_in,
            "successful_votes": people.successful_votes,
            "walkaway": people.walkaway,
            "void_unreplaced": people.void_unreplaced,
            "provisional_held": people.provisional_held,
            "logged_nonvotes": people.logged_nonvotes,
            "remainder": people.remainder(),
            "balanced": people.balanced(),
        },
        "sheets": {
            "supplied": sheets.supplied,
            "cast_counted": sheets.cast_counted,
            "spoiled_or_voided": sheets.spoiled_or_voided,
            "provisional_held": sheets.provisional_held,
            "unused": sheets.unused,
            "mail_outstanding": sheets.mail_outstanding,
            "uncountable": sheets.uncountable,
            "stuffing_extra": sheets.stuffing_extra,
            "remainder": sheets.remainder(),
            "balanced": sheets.balanced(),
        },
    }
