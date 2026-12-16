"""Exhaustive WireBallot PNGs, sharded by contest.

Every selection region appears. Naive 2^n of the whole style is refused.
Write-in ovals are occupancy only; no handwriting on the public image.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations

from clone_names import next_clone_name
from layout import scrub_from_wire
from uuidv7 import uuidv4

FULL_SHARD_MAX = 8


def _regions(book: dict) -> list[dict]:
    out = []
    for face in book.get("faces") or []:
        out.extend(face.get("selection_regions") or [])
    return out


def _index_patterns(n: int) -> list[frozenset[int]]:
    if n <= 0:
        return [frozenset()]
    if n <= FULL_SHARD_MAX:
        return [
            frozenset(i for i in range(n) if bits & (1 << i))
            for bits in range(1 << n)
        ]
    pats = [frozenset()]
    pats.extend(frozenset({i}) for i in range(n))
    pats.extend(frozenset({a, b}) for a, b in combinations(range(n), 2))
    pats.append(frozenset(range(n)))
    return pats


def fixture_suite(book: dict, vote_for: dict[str, int] | None = None) -> list[dict]:
    """One shard per contest: other races unmarked. Occupancy ovals only."""
    vote_for = vote_for or {}
    regions = _regions(book)
    by_contest: dict[str, list[dict]] = defaultdict(list)
    for r in regions:
        by_contest[r["contest_id"]].append(r)
    ballot_id = book.get("printed_code") or ""
    style_id = book.get("ballot_style_id") or ""
    fixtures = []
    used_clones: set[str] = set()
    for contest_id, boxes in by_contest.items():
        vf = int(vote_for.get(contest_id) or 1)
        for idxs in _index_patterns(len(boxes)):
            marked = {boxes[i]["option_id"] for i in idxs}
            n_mark = len(marked)
            marks = [
                {
                    "option_id": r["option_id"],
                    "state": "mark" if r["option_id"] in marked else "no_mark",
                }
                for r in regions
            ]
            marks.sort(key=lambda m: m["option_id"])
            wire = {
                "@type": "ZTE.WireBallot",
                "id": uuidv4(),
                "ballot_id": ballot_id,
                "marks": marks,
            }
            png, sub = scrub_from_wire(
                book,
                wire,
                original_png_sha256="00" * 32,
            )
            digest = sub["cleaned_png_sha256"]
            label = next_clone_name(used_clones)
            used_clones.add(label)
            fixtures.append(
                {
                    "@type": "ZTE.WireBallotFixture",
                    "ballot_style_id": style_id,
                    "shard_contest_id": contest_id,
                    "clone_name": label,
                    "expected_fail": n_mark > vf,
                    "undervote": n_mark < vf,
                    "wire": wire,
                    "png": png,
                    "png_sha256": digest,
                }
            )
    return fixtures
