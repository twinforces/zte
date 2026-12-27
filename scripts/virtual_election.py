#!/usr/bin/env python3
"""Run a virtual Lane County election through CQRS, then count.

Comic-book voters, E-019 precinct styles, register / check-in / dual-commit,
then C++/Go/Rust occupancy. --occupancy-only skips the door.

  python3 scripts/virtual_election.py
  python3 scripts/virtual_election.py --limit 16 --out /tmp/virtual-lane
  python3 scripts/virtual_election.py --occupancy-only
  python3 scripts/virtual_election.py --demo-shots
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (
    ROOT / "services" / "counting",
    ROOT / "services" / "ballot-production",
    ROOT / "services" / "registration",
    ROOT / "services" / "capture",
    ROOT / "services" / "oracle",
    ROOT / "tests" / "harness",
):
    sys.path.insert(0, str(_p))


def _load_counting():
    path = ROOT / "services" / "counting" / "virtual_election.py"
    spec = importlib.util.spec_from_file_location("zte_counting_virtual_election", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


_ve = _load_counting()
SHOTS = _ve.SHOTS
err_counts = _ve.err_counts
export_demo_marked = _ve.export_demo_marked
run_election = _ve.run_election

from virtual_plumbing import run_plumbing  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--limit",
        type=int,
        default=0,
        help="comic voters; 0 means the full roll",
    )
    p.add_argument(
        "--out",
        type=Path,
        default=ROOT / "build" / "virtual-election",
        help="sheet PNG directory",
    )
    p.add_argument(
        "--demo-shots",
        action="store_true",
        help="write a few filled gallery faces into docs/demo/shots",
    )
    p.add_argument(
        "--occupancy-only",
        action="store_true",
        help="skip register / check-in / dual-commit; paint and count only",
    )
    p.add_argument(
        "--no-fabric",
        action="store_true",
        help="DuckDB working set only; do not append facts to the native peer",
    )
    args = p.parse_args(argv)
    if args.demo_shots:
        rows = export_demo_marked(SHOTS)
        print(json.dumps(rows, indent=2))
        return 0
    if args.occupancy_only:
        result = run_election(args.out, limit=args.limit)
        summary = {
            "voters": result["voters"],
            "sheets": result["sheets"],
            "stray_extra_pixels": (result["stray"] or {}).get("extra_pixels"),
            "orders_differ": result["orders_differ"],
            "hashes_match": result["hashes_match"],
            "mismatches": len(result["mismatches"]),
            "go_cvr": result["go_report"]["cvr_report_sha256"],
            "rust_cvr": result["rust_report"]["cvr_report_sha256"],
            "tally": err_counts(result["err"]),
        }
        print(json.dumps(summary, indent=2))
        if result["mismatches"] or not result["hashes_match"]:
            return 1
        return 0
    result = run_plumbing(args.out, limit=args.limit, fabric=not args.no_fabric)
    summary = {
        "registered": result["registered"],
        "pending_proposal_id": result["pending_proposal_id"],
        "eligible": result["eligible"],
        "denied": result["denied"],
        "checked_in": result["checked_in"],
        "walkaway": result["walkaway"],
        "successful_votes": result["successful_votes"],
        "people_balanced": result["people_balanced"],
        "sheets": result["sheets"],
        "stray_commits": result["stray_commits"],
        "agreement": result["agreement"],
        "hashes_match": result["hashes_match"],
        "mismatches": len(result["mismatches"]),
        "fabric": result["fabric"],
        "tally": result["tally"],
    }
    print(json.dumps(summary, indent=2))
    if result["mismatches"] or not result["hashes_match"] or result["agreement"] != "agreed":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
