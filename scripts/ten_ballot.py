#!/usr/bin/env python3
"""Issue and AirPrint kitchen ballots, then ingest platen scans into the test set.

Twelve sheets is the pile: ten issued plus the poison pack. Marking and the
two platen passes are human. After both ScanNext passes, ingest copies the
camera PNGs into tests/harness/kitchen/ (capture test set, not occupancy
fixtures).

  python3 scripts/ten_ballot.py print
  python3 scripts/ten_ballot.py poison
  python3 scripts/ten_ballot.py ingest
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
CAPTURE = os.environ.get("ZTE_CAPTURE", "http://127.0.0.1:8001")
PRINTER = os.environ.get("ZTE_PRINTER", "ET_2750_Series_192_168_7_43__IP_")
KITCHEN = ROOT / "tests" / "harness" / "kitchen"

for _p in (
    ROOT / "tests" / "harness",
    ROOT / "services" / "capture",
    ROOT / "services" / "ballot-production",
):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def _meta() -> dict:
    return {
        "@type": "ZTE.CommandMeta",
        "idempotency_key": os.urandom(8).hex(),
        "issued_at": "2026-12-16T00:00:00Z",
        "actor_key_id": "gov",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["print", "poison", "ingest"])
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
        print("Optional: python3 scripts/ten_ballot.py poison")
        return 0
    if args.step == "poison":
        r = httpx.post(
            f"{REG}/commands/PrintPoisonBatch",
            json={
                "meta": _meta(),
                "body": {
                    "precinct_id": args.precinct,
                    "printer_id": PRINTER,
                },
            },
            timeout=120.0,
        )
        print(r.status_code, r.text[:2000])
        if r.status_code != 200:
            return 1
        out = ROOT / "docs" / "demo" / "ten_ballot_poison.json"
        out.write_text(json.dumps(r.json(), indent=2) + "\n")
        print("wrote", out)
        print("Poison is extra paper. Mix into the pile. Not issued inventory.")
        print("Scan all 12 (pass A, shuffle, pass B), then: python3 scripts/ten_ballot.py ingest")
        return 0
    if args.step == "ingest":
        from kitchen_set import write_kitchen_set

        caps = httpx.get(f"{CAPTURE}/queries/ListCaptures", timeout=30.0)
        if caps.status_code != 200:
            print(caps.status_code, caps.text[:2000])
            return 1
        captures = caps.json()["body"].get("captures") or []
        if not captures:
            print("no captures yet; ScanNext both passes first")
            return 1
        png_by_sha = {}
        for cap in captures:
            sha = cap["png_sha256"]
            blob = httpx.get(f"{CAPTURE}/objects/{sha}", timeout=60.0)
            if blob.status_code != 200:
                print("missing", sha, blob.status_code)
                return 1
            png_by_sha[sha] = blob.content
        image_set = None
        listed = httpx.get(f"{CAPTURE}/queries/ImageSet", timeout=30.0)
        if listed.status_code == 200:
            image_set = listed.json().get("body")
        book = None
        preview = httpx.get(
            f"{REG}/queries/PublishedBallotDefinition",
            params={"precinct_id": args.precinct},
            headers={"X-ZTE-Actor-Key-Id": "gov"},
            timeout=30.0,
        )
        if preview.status_code == 200:
            book = (preview.json().get("body") or {}).get("book")
        else:
            face = httpx.get(
                f"{REG}/queries/BallotFacePreview",
                params={"precinct_id": args.precinct},
                headers={"X-ZTE-Actor-Key-Id": "gov"},
                timeout=30.0,
            )
            if face.status_code == 200:
                book = face.json().get("body")
        man = write_kitchen_set(
            KITCHEN,
            captures=captures,
            png_by_sha=png_by_sha,
            image_set=image_set,
            book=book,
        )
        print("wrote", KITCHEN, "count", man["count"])
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
