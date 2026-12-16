"""1 person = 1 successful vote; voids and the rest are logs."""

from __future__ import annotations

from close import PeopleClose, SheetClose


def test_spoil_then_replacement_is_one_person() -> None:
    people = PeopleClose(
        checked_in=1,
        successful_votes=1,
        walkaway=0,
        void_unreplaced=0,
        provisional_held=0,
    )
    sheets = SheetClose(
        supplied=2,
        cast_counted=1,
        spoiled_or_voided=1,
        provisional_held=0,
        unused=0,
    )
    assert people.balanced()
    assert sheets.balanced()


def test_void_without_replacement_is_a_log_not_a_vote() -> None:
    people = PeopleClose(
        checked_in=10,
        successful_votes=9,
        walkaway=0,
        void_unreplaced=1,
        provisional_held=0,
    )
    assert people.logged_nonvotes == 1
    assert people.balanced()


def test_walkaway_and_provisional_explain_the_door() -> None:
    people = PeopleClose(
        checked_in=1000,
        successful_votes=980,
        walkaway=12,
        void_unreplaced=3,
        provisional_held=5,
    )
    assert people.balanced()
    assert people.successful_votes + people.logged_nonvotes == 1000


def test_unexplained_extra_person_fails_people_identity() -> None:
    people = PeopleClose(
        checked_in=1000,
        successful_votes=1005,
        walkaway=0,
        void_unreplaced=0,
        provisional_held=0,
    )
    assert people.remainder() == -5
    assert not people.balanced()


def test_stuffed_sheet_is_not_a_person() -> None:
    people = PeopleClose(
        checked_in=1000,
        successful_votes=1000,
        walkaway=0,
        void_unreplaced=0,
        provisional_held=0,
    )
    sheets = SheetClose(
        supplied=1000,
        cast_counted=1005,
        spoiled_or_voided=0,
        provisional_held=0,
        unused=0,
        stuffing_extra=5,
    )
    assert people.balanced()
    assert not sheets.balanced()
    assert sheets.remainder() == 0
