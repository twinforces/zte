"""Variable-count random riffle on a 6–12 bin collator.

Commercial machines have 6–12 bins. Draw k uniformly from 2..bins, then do
exactly k passes. Each sheet is assigned to a random bin. Restack, optional
cut. Software does not spin the precinct hopper. Final order is the printed
`U`s. Not a cryptographic shuffle. No bin/cut log.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

DEFAULT_SHEETS = 100
DEFAULT_BINS = 10
MIN_BINS = 6
MAX_BINS = 12


def rising_sequences(order: list[int]) -> int:
    """Bayer–Diaconis rising sequences. Identity is 1; random N≈100 expects ~50.5."""
    n = len(order)
    if n <= 1:
        return n
    pos = [0] * n
    for i, card in enumerate(order):
        pos[card] = i
    rs = 1
    for card in range(n - 1):
        if pos[card + 1] < pos[card]:
            rs += 1
    return rs


def adjacent_preserved(order: list[int]) -> int:
    """How many original neighbors (i, i+1) are still next to each other."""
    n = len(order)
    if n <= 1:
        return 0
    pos = [0] * n
    for i, card in enumerate(order):
        pos[card] = i
    keep = 0
    for card in range(n - 1):
        if abs(pos[card] - pos[card + 1]) == 1:
            keep += 1
    return keep


def deal_random_bins(
    stack: list[int],
    bins: int,
    choices: list[int],
) -> list[list[int]]:
    """Index 0 is top. Assign each sheet to a pile; preserve order inside a pile."""
    if not MIN_BINS <= bins <= MAX_BINS:
        raise ValueError(f"collators in this recipe have {MIN_BINS}–{MAX_BINS} bins")
    if len(choices) != len(stack):
        raise ValueError("one bin choice per sheet")
    piles: list[list[int]] = [[] for _ in range(bins)]
    for sheet, which in zip(stack, choices):
        if not 0 <= which < bins:
            raise ValueError("bin choice out of range")
        piles[which].append(sheet)
    return piles


def restack(piles: list[list[int]], pile_order: list[int]) -> list[int]:
    """Concatenate piles. pile_order[0] becomes the top packet."""
    out: list[int] = []
    for i in pile_order:
        out.extend(piles[i])
    return out


def cut(stack: list[int], k: int) -> list[int]:
    """Move the top k sheets to the bottom. k in 1..len-1."""
    n = len(stack)
    if n <= 1:
        return list(stack)
    if not 1 <= k <= n - 1:
        raise ValueError("cut must take at least one sheet and leave at least one")
    return stack[k:] + stack[:k]


@dataclass(frozen=True)
class ShuffleResult:
    sheets: int
    bins: int
    passes: int
    seed: int | None
    order: tuple[int, ...]
    rising_after_pass: tuple[int, ...]

    @property
    def n(self) -> int:
        return self.sheets

    @property
    def rising_sequences(self) -> int:
        return rising_sequences(list(self.order))

    @property
    def adjacent_preserved(self) -> int:
        return adjacent_preserved(list(self.order))


def shuffle_stack(
    sheets: int = DEFAULT_SHEETS,
    *,
    bins: int = DEFAULT_BINS,
    seed: int | None = None,
    rng: random.Random | None = None,
    cut_each_pass: bool = True,
    passes: int | None = None,
) -> ShuffleResult:
    if sheets < 2:
        raise ValueError("need at least two sheets")
    if not MIN_BINS <= bins <= MAX_BINS:
        raise ValueError(f"bin count must be {MIN_BINS}–{MAX_BINS}")
    rnd = rng or random.Random(seed)
    k = passes if passes is not None else rnd.randint(2, bins)
    if not 2 <= k <= bins:
        raise ValueError("k must be in 2..bins")
    stack = list(range(sheets))
    rising: list[int] = []
    for _ in range(k):
        choices = [rnd.randrange(bins) for _ in stack]
        piles = deal_random_bins(stack, bins, choices)
        pile_order = list(range(bins))
        rnd.shuffle(pile_order)
        stack = restack(piles, pile_order)
        if cut_each_pass and len(stack) > 1:
            stack = cut(stack, rnd.randrange(1, sheets))
        rising.append(rising_sequences(stack))
    return ShuffleResult(
        sheets=sheets,
        bins=bins,
        passes=k,
        seed=seed,
        order=tuple(stack),
        rising_after_pass=tuple(rising),
    )


def apply_to_ids(ids: list[str], order: tuple[int, ...]) -> list[str]:
    if len(ids) != len(order):
        raise ValueError("id list must match permutation length")
    return [ids[i] for i in order]


def format_result(result: ShuffleResult, ids: list[str] | None = None) -> str:
    expect = (result.sheets + 1) / 2
    lines = [
        f"Variable-count riffle  sheets={result.sheets}  bins={result.bins}  "
        f"k={result.passes}"
        + (f"  seed={result.seed}" if result.seed is not None else ""),
        "k was drawn from 2..bins. Final order is the printed sheet IDs. No bin/cut log.",
        f"Rising sequences: {result.rising_sequences} (random ~{expect:.1f}).",
        f"Original adjacent pairs still touching: {result.adjacent_preserved} / {result.sheets - 1}.",
        "",
        "Final order (top first):",
    ]
    if ids is not None:
        lines.append(" ".join(apply_to_ids(ids, result.order)))
    else:
        lines.append(" ".join(str(x) for x in result.order))
    return "\n".join(lines)
