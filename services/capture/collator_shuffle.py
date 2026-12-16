"""Prime-step collator shuffle for a physical ballot stack.

Software does not spin the precinct hopper. This module simulates the
mechanical procedure so an operator can print a log (primes and cuts)
and so we can check mixing. It is not a cryptographic shuffle.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

DEFAULT_N = 100
DEFAULT_PASSES = 5
DEFAULT_PRIME_MAX = 40
PRIMES_LE_40 = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)


def primes_at_most(limit: int) -> tuple[int, ...]:
    if limit < 2:
        return ()
    s = [True] * (limit + 1)
    s[0] = s[1] = False
    for i in range(2, int(limit**0.5) + 1):
        if s[i]:
            step = i
            start = i * i
            s[start : limit + 1 : step] = [False] * (((limit - start) // step) + 1)
    return tuple(i for i, ok in enumerate(s) if ok)


def usable_primes(n: int, prime_max: int = DEFAULT_PRIME_MAX) -> tuple[int, ...]:
    """Piles need 2 ≤ p ≤ min(n, prime_max). One pile is not a shuffle."""
    cap = min(n, prime_max)
    return tuple(p for p in primes_at_most(cap) if p >= 2)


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


def deal_round_robin(stack: list[int], p: int) -> list[int]:
    """Index 0 is top. Deal top-to-bottom into p piles; restack pile 0 on top.

    Gathering last-bin-first is the same modular interleave reversed. The
    published mixing table (one pass ≈ 14 rising sequences at N=100) is this
    convention: first pile is the top packet.
    """
    if p < 2:
        raise ValueError("need at least two piles")
    piles: list[list[int]] = [[] for _ in range(p)]
    for i, sheet in enumerate(stack):
        piles[i % p].append(sheet)
    out: list[int] = []
    for pile in piles:
        out.extend(pile)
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
class PassLog:
    prime: int
    cut: int
    rising_sequences: int


@dataclass(frozen=True)
class ShuffleLog:
    n: int
    passes: int
    seed: int | None
    primes: tuple[int, ...]
    order: tuple[int, ...]
    pass_logs: tuple[PassLog, ...]

    @property
    def rising_sequences(self) -> int:
        return rising_sequences(list(self.order))


def shuffle_stack(
    n: int = DEFAULT_N,
    passes: int = DEFAULT_PASSES,
    *,
    seed: int | None = None,
    prime_max: int = DEFAULT_PRIME_MAX,
    rng: random.Random | None = None,
    cuts: list[int] | None = None,
    primes: list[int] | None = None,
) -> ShuffleLog:
    if n < 2:
        raise ValueError("need at least two sheets")
    if passes < 1:
        raise ValueError("need at least one pass")
    pool = usable_primes(n, prime_max)
    if not pool:
        raise ValueError("no usable primes for this N")
    rnd = rng or random.Random(seed)
    stack = list(range(n))
    logs: list[PassLog] = []
    for i in range(passes):
        p = primes[i] if primes is not None else rnd.choice(pool)
        if p not in pool:
            raise ValueError(f"prime {p} is not usable for n={n}")
        stack = deal_round_robin(stack, p)
        if cuts is not None:
            k = cuts[i]
        else:
            k = rnd.randrange(1, n)
        stack = cut(stack, k)
        logs.append(PassLog(prime=p, cut=k, rising_sequences=rising_sequences(stack)))
    return ShuffleLog(
        n=n,
        passes=passes,
        seed=seed,
        primes=pool,
        order=tuple(stack),
        pass_logs=tuple(logs),
    )


def format_operator_log(log: ShuffleLog) -> str:
    lines = [
        f"Collator prime-step shuffle  N={log.n}  passes={log.passes}"
        + (f"  seed={log.seed}" if log.seed is not None else ""),
        f"Usable primes (≤ {max(log.primes)}): {', '.join(str(p) for p in log.primes)}",
        "Jog the stack. Then for each pass: deal round-robin into p piles,",
        "restack pile 0 on top (first bin is the top packet), cut once",
        "(top packet to the bottom).",
        "",
    ]
    for i, p in enumerate(log.pass_logs, start=1):
        lines.append(
            f"Pass {i}: p={p.prime} piles. Cut {p.cut} from the top to the bottom. "
            f"Rising sequences now {p.rising_sequences}."
        )
    lines.append("")
    lines.append(f"Final rising sequences: {log.rising_sequences} (random ~{(log.n + 1) / 2:.1f}).")
    lines.append("This is not a cryptographic shuffle. Observers watch the collator and the cuts.")
    return "\n".join(lines)
