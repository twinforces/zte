"""People vs sheets at precinct close.

One person is one successful counted vote. Spoils, voids, walk-aways, and
held provisionals are attributed logs. They are not a second vote. Scanner
contest totals are not in either identity.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PeopleClose:
    """Unique check-in persons, not sheet count.

    A spoil-then-replacement is one successful vote plus a voided *sheet*.
    The person sits in ``successful_votes``, not in ``void_unreplaced``.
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


@dataclass(frozen=True)
class SheetClose:
    """EAC-shaped inventory. ``cast_counted`` is unique committed ``U``."""

    supplied: int
    cast_counted: int
    spoiled_or_voided: int
    provisional_held: int
    unused: int
    stuffing_extra: int = 0

    def remainder(self) -> int:
        accounted = (
            self.cast_counted
            + self.spoiled_or_voided
            + self.provisional_held
            + self.unused
            - self.stuffing_extra
        )
        return self.supplied - accounted

    def balanced(self) -> bool:
        return self.remainder() == 0 and self.stuffing_extra == 0
