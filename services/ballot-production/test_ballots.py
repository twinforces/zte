"""Arbitrary test ballots: clone-name candidates and public-domain measures."""

from __future__ import annotations

from itertools import permutations
import random

from clone_names import next_clone_name
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from measure_lines import next_measure_line


def _seq_pool() -> list[list[str]]:
    return [list(p) for p in permutations(SLOPPY_EXAMPLE_ALLOW_LIST, 2)]


def arbitrary_test_ballot(
    *,
    offices: int = 1,
    candidates_per_office: int = 2,
    initiatives: int = 2,
    propositions: int = 0,
    write_in: bool = False,
    printed_code: str = "U-TEST-1",
    seed: int = 1,
) -> dict:
    """Layout spec: comic clones on offices, Shakespeare/poems on measures."""
    rng = random.Random(seed)
    seqs = _seq_pool()
    rng.shuffle(seqs)
    used_people: set[str] = set()
    used_lines: set[str] = set()
    contests: list[dict] = []

    def take_seq() -> list[str]:
        if not seqs:
            raise ValueError("not enough distinctive emoji pairs for this ballot")
        return seqs.pop()

    measure_glyph: str | None = None

    def take_measure_seq() -> list[str]:
        nonlocal measure_glyph
        if measure_glyph is None:
            s = take_seq()
            measure_glyph = s[0]
            return s
        for i, s in enumerate(seqs):
            if s[0] == measure_glyph:
                return seqs.pop(i)
        raise ValueError("need more sequences with the measure party glyph")

    for i in range(offices):
        opts = []
        for j in range(candidates_per_office):
            name = next_clone_name(used_people, rng)
            used_people.add(name)
            seq = take_seq()
            opts.append(
                {
                    "id": f"office-{i}-c{j}",
                    "name": name,
                    "party_id": "a" if j % 2 == 0 else "b",
                    "sequence": seq,
                }
            )
        contests.append(
            {
                "id": f"office-{i}",
                "name": f"Office {i + 1}",
                "kind": "candidate_office",
                "vote_for": 1,
                "write_in": write_in,
                "options": opts,
            }
        )

    for kind, n, prefix in (
        ("initiative", initiatives, "init"),
        ("proposition", propositions, "prop"),
    ):
        for i in range(n):
            title = next_measure_line(used_lines, rng)
            used_lines.add(title)
            yes, no = take_measure_seq(), take_measure_seq()
            contests.append(
                {
                    "id": f"{prefix}-{i}",
                    "name": title,
                    "kind": kind,
                    "vote_for": 1,
                    "options": [
                        {
                            "id": f"{prefix}-{i}-yes",
                            "name": "Yes",
                            "party_id": "measure",
                            "sequence": yes,
                        },
                        {
                            "id": f"{prefix}-{i}-no",
                            "name": "No",
                            "party_id": "measure",
                            "sequence": no,
                        },
                    ],
                }
            )

    party_glyph: dict[str, str] = {}
    for c in contests:
        for o in c["options"]:
            seq = o["sequence"]
            if o.get("party_id") and seq:
                party_glyph.setdefault(o["party_id"], seq[0])

    return {
        "ballot_style_id": "style-arbitrary",
        "printed_code": printed_code,
        "title": "Arbitrary test ballot",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": party_glyph,
        "contests": contests,
    }
