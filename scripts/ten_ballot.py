#!/usr/bin/env python3
"""Issue and AirPrint ten ballots for the kitchen-table test.

Marking, shuffling, and the two platen passes are human. Pairing is
PairScanPasses after both scan lists exist.

  python3 scripts/ten_ballot.py print
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
REG = os.environ.get("ZTE_REG", "http://127.0.0.1:8000")
PRINTER = os.environ.get("ZTE_PRINTER", "EPSON_ET_2750_Series")


def _meta() -> dict:
    return {
        "@type": "ZTE.CommandMeta",
        "idempotency_key": os.urandom(8).hex(),
        "issued_at": "2026-12-16T00:00:00Z",
        "actor_key_id": "gov",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["print"])
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--precinct", default="p1")
    args = parser.parse_args()
    if args.step == "print":
        r = httpx.post(
            f"{REG}/commands/PrintIssuedBatch",
            json={
                "meta": _meta(),
                "body": {
                    "count": args.count,
                    "precinct_id": args.precinct,
                    "printer_id": PRINTER,
                },
            },
            timeout=120.0,
        )
        print(r.status_code, r.text[:2000])
        if r.status_code != 200:
            return 1
        out = ROOT / "docs" / "demo" / "ten_ballot_issued.json"
        out.write_text(json.dumps(r.json(), indent=2) + "\n")
        print("wrote", out)
        print("Mark with a sharpie. Scan right-way, shuffle, scan wrong-way.")
        print("Then PairScanPasses by U.")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
