#!/usr/bin/env python3
"""Print an operator log for the mechanical collator + prime-step shuffle.

  python3 scripts/collator_shuffle.py
  python3 scripts/collator_shuffle.py --n 100 --passes 5 --seed 1
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "capture"))

from collator_shuffle import (  # noqa: E402
    DEFAULT_N,
    DEFAULT_PASSES,
    DEFAULT_PRIME_MAX,
    format_operator_log,
    shuffle_stack,
)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Simulate a collator prime-step shuffle")
    p.add_argument("--n", type=int, default=DEFAULT_N, help="sheet count (default 100)")
    p.add_argument("--passes", type=int, default=DEFAULT_PASSES, help="passes (default 5)")
    p.add_argument("--seed", type=int, default=None, help="reproducible RNG seed")
    p.add_argument("--prime-max", type=int, default=DEFAULT_PRIME_MAX)
    p.add_argument("--json", action="store_true", help="machine-readable permutation + log")
    args = p.parse_args(argv)
    log = shuffle_stack(args.n, args.passes, seed=args.seed, prime_max=args.prime_max)
    if args.json:
        print(
            json.dumps(
                {
                    "n": log.n,
                    "passes": log.passes,
                    "seed": log.seed,
                    "rising_sequences": log.rising_sequences,
                    "pass_logs": [
                        {
                            "prime": row.prime,
                            "cut": row.cut,
                            "rising_sequences": row.rising_sequences,
                        }
                        for row in log.pass_logs
                    ],
                    "order": list(log.order),
                    "checklist": format_operator_log(log),
                },
                indent=2,
            )
        )
        return 0
    print(format_operator_log(log))
    print()
    print("Final order (0 = original top):")
    print(" ".join(str(x) for x in log.order))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
