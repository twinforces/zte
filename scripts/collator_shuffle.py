#!/usr/bin/env python3
"""Simulate a 6–12 bin collator riffle with random pass count k in 2..bins.

  python3 scripts/collator_shuffle.py
  python3 scripts/collator_shuffle.py --bins 10 --sheets 100 --seed 1
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "capture"))

from collator_shuffle import (  # noqa: E402
    DEFAULT_BINS,
    DEFAULT_SHEETS,
    MAX_BINS,
    MIN_BINS,
    format_result,
    shuffle_stack,
)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Simulate a 6–12 bin random riffle (k drawn from 2..bins)"
    )
    p.add_argument(
        "--bins",
        type=int,
        default=DEFAULT_BINS,
        help=f"machine bin count (default {DEFAULT_BINS}; {MIN_BINS}–{MAX_BINS})",
    )
    p.add_argument(
        "--sheets",
        type=int,
        default=DEFAULT_SHEETS,
        help="ballot count (default 100)",
    )
    p.add_argument("--seed", type=int, default=None, help="reproducible RNG seed")
    p.add_argument("--no-cut", action="store_true", help="skip the optional hand cut")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    result = shuffle_stack(
        args.sheets,
        bins=args.bins,
        seed=args.seed,
        cut_each_pass=not args.no_cut,
    )
    if args.json:
        print(
            json.dumps(
                {
                    "sheets": result.sheets,
                    "bins": result.bins,
                    "k": result.passes,
                    "seed": result.seed,
                    "rising_sequences": result.rising_sequences,
                    "adjacent_preserved": result.adjacent_preserved,
                    "rising_after_pass": list(result.rising_after_pass),
                    "order": list(result.order),
                },
                indent=2,
            )
        )
        return 0
    print(format_result(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
