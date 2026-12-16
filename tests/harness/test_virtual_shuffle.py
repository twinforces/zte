"""Virtual shuffle at count. Not the collator. Not the lab hopper."""

from __future__ import annotations

from copy import deepcopy

from hopper import permute as lab_permute
from nist_out import compare_counter_reports, counter_report
from virtual_shuffle import permute_committed, virtual_shuffle

STAMP = "2026-12-16T17:00:00Z"
OPTION_CONTEST = {"dan": "mayor", "ada": "mayor"}


def _wire(u: str, marked: str) -> dict:
    return {
        "ballot_id": u,
        "marks": [
            {"option_id": "ada", "state": "mark" if marked == "ada" else "no_mark"},
            {"option_id": "dan", "state": "mark" if marked == "dan" else "no_mark"},
        ],
    }


def test_permute_is_deterministic_and_not_identity() -> None:
    items = ["a", "b", "c", "d", "e"]
    once = permute_committed(items, "seed-1")
    twice = permute_committed(items, "seed-1")
    other = permute_committed(items, "seed-2")
    assert once == twice
    assert once != items
    assert other != once
    assert sorted(once) == sorted(items)
    assert items == ["a", "b", "c", "d", "e"]


def test_count_seed_does_not_match_lab_hopper() -> None:
    items = ["a", "b", "c", "d", "e"]
    assert permute_committed(items, "seed-1") != lab_permute(items, "seed-1")


def test_each_counter_gets_its_own_order() -> None:
    wires = [
        _wire("U-1", "dan"),
        _wire("U-2", "ada"),
        _wire("U-3", "dan"),
        _wire("U-4", "ada"),
        _wire("U-5", "dan"),
    ]
    recs = [
        virtual_shuffle(
            deepcopy(wires),
            seed=f"set-1:{name}",
            counter_id=name,
            image_set_id="set-1",
            shuffled_at=STAMP,
        )["record"]
        for name in ("cpp", "go", "rust")
    ]
    orders = [tuple(r["order"]) for r in recs]
    assert len(set(orders)) == 3
    for rec, name in zip(recs, ("cpp", "go", "rust")):
        assert rec["@type"] == "ZTE.VirtualShuffle"
        assert rec["counter_id"] == name
        assert rec["image_set_id"] == "set-1"
        assert len(rec["order_sha256"]) == 64
        assert sorted(rec["order"]) == sorted(w["ballot_id"] for w in wires)


def test_shuffled_inputs_still_agree_on_nist_hashes() -> None:
    wires = [
        _wire("U-1", "dan"),
        _wire("U-2", "ada"),
        _wire("U-3", "dan"),
    ]
    reports = []
    for name in ("cpp", "go", "rust"):
        shuffled = permute_committed(wires, f"set-hash:{name}")
        pack = counter_report(
            counter_id=name,
            image_set_id="set-hash",
            wires=shuffled,
            option_contest=OPTION_CONTEST,
            generated_at=STAMP,
            completed_at=STAMP,
        )
        reports.append(pack["report"])
    out = compare_counter_reports(reports, image_set_id="set-hash", decided_at=STAMP)
    assert out["disagreement"] is None
    assert out["agreement"]["status"] == "agreed"
