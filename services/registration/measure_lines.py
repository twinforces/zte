"""Public-domain poem and Shakespeare bits for test initiatives.

Demo measure titles only. Not statute text.
"""

from __future__ import annotations

from pathlib import Path
import random

LINES_PATH = (
    Path(__file__).resolve().parents[2]
    / "third_party"
    / "public-domain-lines"
    / "lines.txt"
)


def load_measure_lines(path: Path | None = None) -> tuple[str, ...]:
    p = path or LINES_PATH
    lines = []
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            lines.append(s)
    return tuple(lines)


MEASURE_LINES = load_measure_lines()


def next_measure_line(
    used: set[str] | None = None, rng: random.Random | None = None
) -> str:
    """Same unused-pick as clone names, on the poem/Shakespeare list."""
    # Reuse suffix logic by swapping the catalog through a tiny local copy.
    taken = {u for u in (used or set()) if u}
    pool = [n for n in MEASURE_LINES if n not in taken]
    pick = (rng or random).choice(pool) if pool else None
    if pick:
        return pick
    n = 2
    while True:
        for base in MEASURE_LINES:
            cand = f"{base} ({n})"
            if cand not in taken:
                return cand
        n += 1
