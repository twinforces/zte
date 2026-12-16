"""2- or 3-bin random riffle for a physical ballot stack.

Commercial collators are 6–12 bins; we only need two or three. Each sheet
is assigned to a random bin (equal probability). Restack the piles, optional
hand cut. Software does not spin the precinct hopper. Final order is the
printed `U`s. Not a cryptographic shuffle.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

DEFAULT_N = 100
DEFAULT_PASSES = 6
DEFAULT_BINS = 2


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
    if bins not in (2, 3):
        raise ValueError("collators in this recipe use 2 or 3 bins")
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
    """Move the top k sheets to the bottom. k in 1..n-1."""
    n = len(stack)
    if n <= 1:
        return list(stack)
    if not 1 <= k <= n - 1:
        raise ValueError("cut must take at least one sheet and leave at least one")
    return stack[k:] + stack[:k]


@dataclass(frozen=True)
class ShuffleResult:
    n: int
    passes: int
    bins: int
    seed: int | None
    order: tuple[int, ...]
    rising_after_pass: tuple[int, ...]

    @property
    def rising_sequences(self) -> int:
        return rising_sequences(list(self.order))

    @property
    def adjacent_preserved(self) -> int:
        return adjacent_preserved(list(self.order))


def shuffle_stack(
    n: int = DEFAULT_N,
    passes: int = DEFAULT_PASSES,
    *,
    bins: int = DEFAULT_BINS,
    seed: int | None = None,
    rng: random.Random | None = None,
    cut_each_pass: bool = True,
) -> ShuffleResult:
    if n < 2:
        raise ValueError("need at least two sheets")
    if passes < 1:
        raise ValueError("need at least one pass")
    if bins not in (2, 3):
        raise ValueError("use 2 or 3 bins")
    rnd = rng or random.Random(seed)
    stack = list(range(n))
    rising: list[int] = []
    for _ in range(passes):
        choices = [rnd.randrange(bins) for _ in stack]
        piles = deal_random_bins(stack, bins, choices)
        pile_order = list(range(bins))
        rnd.shuffle(pile_order)
        stack = restack(piles, pile_order)
        if cut_each_pass and len(stack) > 1:
            stack = cut(stack, rnd.randrange(1, n))
        rising.append(rising_sequences(stack))
    return ShuffleResult(
        n=n,
        passes=passes,
        bins=bins,
        seed=seed,
        order=tuple(stack),
        rising_after_pass=tuple(rising),
    )


def apply_to_ids(ids: list[str], order: tuple[int, ...]) -> list[str]:
    if len(ids) != len(order):
        raise ValueError("id list must match permutation length")
    return [ids[i] for i in order]


def format_result(result: ShuffleResult, ids: list[str] | None = None) -> str:
    expect = (result.n + 1) / 2
    lines = [
        f"2–3 bin random riffle  N={result.n}  bins={result.bins}  passes={result.passes}"
        + (f"  seed={result.seed}" if result.seed is not None else ""),
        "Final order is the printed sheet IDs. No bin/cut log.",
        f"Rising sequences: {result.rising_sequences} (random ~{expect:.1f}).",
        f"Original adjacent pairs still touching: {result.adjacent_preserved} / {result.n - 1}.",
        "",
        "Final order (top first):",
    ]
    if ids is not None:
        lines.append(" ".join(apply_to_ids(ids, result.order)))
    else:
        lines.append(" ".join(str(x) for x in result.order))
    return "\n".join(lines)
