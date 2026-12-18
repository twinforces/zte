"""Virtual Lane election: comic roll, occupancy paint, shuffle, Go+Rust count."""

from __future__ import annotations

from pathlib import Path

from comic_voters import comic_roll
from lane_county_proof import PRECINCT_STYLES
from native_cqrs import need_bin
from virtual_election import (
    GO_BIN,
    GO_BUILD,
    RUST_BIN,
    RUST_BUILD,
    assign_roll,
    err_counts,
    run_election,
    style_books,
)


def _need_counters() -> None:
    need_bin(GO_BIN, GO_BUILD, "go")
    need_bin(RUST_BIN, RUST_BUILD, "cargo")


def test_assign_round_robin_lane_precincts() -> None:
    people = comic_roll()[:8]
    roll = assign_roll(people=people)
    assert len(roll) == 8
    precincts = [r["precinct_id"] for r in roll]
    assert set(precincts) == set(PRECINCT_STYLES)
    assert precincts[0] != precincts[1]


def test_lane_styles_layout() -> None:
    books = style_books()
    assert set(books) == set(PRECINCT_STYLES)
    for precinct, book in books.items():
        assert book["page_count"] >= 1
        assert book["faces"]
        ovals = [r for f in book["faces"] for r in f["selection_regions"]]
        assert ovals, precinct


def test_virtual_lane_go_and_rust_agree(tmp_path: Path) -> None:
    _need_counters()
    people = comic_roll()[:8]
    result = run_election(tmp_path, limit=8, people=people)
    assert result["voters"] == 8
    assert result["sheets"] >= 8
    assert result["stray"] is not None
    assert result["stray"]["extra_pixels"] >= 144
    assert result["orders_differ"]
    assert result["mismatches"] == []
    assert result["hashes_match"]
    assert result["go_report"]["cvr_report_sha256"] == result["rust_report"][
        "cvr_report_sha256"
    ]
    tally = err_counts(result["err"])
    senator = tally.get("us-senator")
    assert senator
    assert sum(senator.values()) >= 1
