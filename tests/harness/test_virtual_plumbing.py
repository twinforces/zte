"""Virtual Lane plumbing: register, check-in, dual-commit, C++/Go/Rust agree."""

from __future__ import annotations

import shutil
from pathlib import Path

from comic_voters import comic_roll
from native_cqrs import need_bin
from virtual_election import CPP_BIN, CPP_BUILD, GO_BIN, GO_BUILD, RUST_BIN, RUST_BUILD
from virtual_plumbing import run_plumbing


def _need_counters() -> None:
    cxx = "clang++" if shutil.which("clang++") else "g++"
    need_bin(CPP_BIN, CPP_BUILD, cxx)
    need_bin(GO_BIN, GO_BUILD, "go")
    need_bin(RUST_BIN, RUST_BUILD, "cargo")


def test_virtual_lane_plumbing_checks_in_and_agrees(tmp_path: Path) -> None:
    _need_counters()
    people = comic_roll()[:8]
    result = run_plumbing(tmp_path, limit=8, people=people, fabric=False)
    assert result["fabric"]["used"] is False
    assert result["registered"] == 7
    assert result["pending_proposal_id"]
    assert result["pending_count"] >= 1
    assert result["eligible"] >= 2
    denied_ids = {row["voter_id"] for row in result["denied"]}
    assert result["checked_in"] == result["eligible"]
    assert result["walkaway"] == 1
    assert result["successful_votes"] == result["eligible"] - 1
    assert result["people_balanced"] is True
    assert result["sheets"] >= result["successful_votes"]
    assert result["stray"] is not None
    assert result["stray_commits"] >= 1
    assert result["published"] == "ZTE.PublishedImageSet"
    assert result["orders_differ"] is True
    assert result["agreement"] == "agreed"
    assert result["mismatches"] == []
    assert result["hashes_match"] is True
    for row in result["denied"]:
        assert row["voter_id"] in denied_ids
        assert row["reason"] in {"felon", "po-box-residence"}
