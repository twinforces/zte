"""Cameras will not count 100%. Uncountable is inventory, not a silent miss."""

from __future__ import annotations

from close import precinct_close


def test_uncountable_is_in_the_sheet_identity() -> None:
    people, sheets = precinct_close(
        check_ins=["p1", "p2"],
        issued=[
            {"person_id": "p1", "printed_code": "U1", "channel": "precinct"},
            {"person_id": "p2", "printed_code": "U2", "channel": "precinct"},
        ],
        walkaways=[],
        voids=[],
        provisionals=[],
        committed_codes=["U1"],
        uncountable=[{"printed_code": "U2", "reason": "dual_scan_mismatch"}],
    )
    assert sheets.cast_counted == 1
    assert sheets.uncountable == 1
    assert sheets.balanced()
    assert people.successful_votes == 1


def test_two_reasons_on_one_u_count_once() -> None:
    _, sheets = precinct_close(
        check_ins=[],
        issued=[{"person_id": "p1", "printed_code": "U1"}],
        walkaways=[],
        voids=[],
        provisionals=[],
        committed_codes=[],
        uncountable=[
            {"printed_code": "U1", "reason": "torn"},
            {"printed_code": "U1", "reason": "unreadable"},
        ],
    )
    assert sheets.uncountable == 1
    assert sheets.balanced()
