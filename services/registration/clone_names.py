"""Unnamed clones get a comic-book label, Elasticsearch 2.x style.

The list is third_party/elasticsearch-names/names.txt. Demo labels only.
"""

from __future__ import annotations

from pathlib import Path
import random

NAMES_PATH = (
    Path(__file__).resolve().parents[2]
    / "third_party"
    / "elasticsearch-names"
    / "names.txt"
)


def load_clone_names(path: Path | None = None) -> tuple[str, ...]:
    p = path or NAMES_PATH
    names = []
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            names.append(s)
    return tuple(names)


CLONE_NAMES = load_clone_names()


def next_clone_name(
    used: set[str] | None = None, rng: random.Random | None = None
) -> str:
    """Pick an unused name. If the list is exhausted, suffix -2, -3, …"""
    taken = {u for u in (used or set()) if u}
    pool = [n for n in CLONE_NAMES if n not in taken]
    pick = (rng or random).choice(pool) if pool else None
    if pick:
        return pick
    n = 2
    while True:
        for base in CLONE_NAMES:
            cand = f"{base}-{n}"
            if cand not in taken:
                return cand
        n += 1
