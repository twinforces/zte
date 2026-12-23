#!/usr/bin/env python3
"""Load capture + counting with a disagreement pair, envelope, and write-in crop."""

from __future__ import annotations

import base64
import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "capture"))
sys.path.insert(0, str(ROOT / "services" / "ballot-production"))
sys.path.insert(0, str(ROOT / "services" / "counting"))

from hand_marks import disagreement_pair, kitchen_book  # noqa: E402
from layout import paint_book_png  # noqa: E402

CAP = os.environ.get("ZTE_CAP_URL", "http://127.0.0.1:8001")
COUNT = os.environ.get("ZTE_COUNT_URL", "http://127.0.0.1:8002")


def cmd(base: str, name: str, body: dict, actor: str = "gov") -> dict:
    r = httpx.post(
        f"{base}/commands/{name}",
        json={"meta": {"actor_key_id": actor}, "body": body},
        timeout=30,
    )
    if r.status_code >= 400 and r.status_code != 409:
        r.raise_for_status()
    return {"status": r.status_code, "json": r.json()}


def main() -> None:
    book, ada, dan = disagreement_pair()
    sha_a = httpx.put(f"{CAP}/objects", content=ada, timeout=30).json()["png_sha256"]
    sha_b = httpx.put(f"{CAP}/objects", content=dan, timeout=30).json()["png_sha256"]
    disagree = cmd(
        CAP,
        "CommitImagePair",
        {
            "pair_id": book["printed_code"],
            "png_sha256_a": sha_a,
            "png_sha256_b": sha_b,
            "book": book,
            "vote_for": {"mayor": 1},
        },
    )
    print("disagreement", disagree["status"], disagree["json"].get("code"))
    cmd(CAP, "RecordMailReceived", {"person_id": "ann", "printed_code": "Um"})
    win_book = kitchen_book(printed_code="bbbbbbbb-bbbb-4ccc-8ddd-eeeeeeeeeeee", write_in=True)
    png = paint_book_png(win_book, {"mayor:write-in"})
    wire = {
        "@type": "ZTE.WireBallot",
        "ballot_id": win_book["printed_code"],
        "marks": [
            {"option_id": "ada", "state": "no_mark"},
            {"option_id": "dan", "state": "no_mark"},
            {"option_id": "mayor:write-in", "state": "mark"},
        ],
    }
    cropped = cmd(
        COUNT,
        "CropOccupiedWriteIns",
        {
            "book": win_book,
            "wire": wire,
            "png_base64": base64.b64encode(png).decode(),
        },
    )
    print("writein", cropped["status"], cropped["json"].get("crops", [{}])[0].get("id"))
    cmd(
        COUNT,
        "RecordWriteInCure",
        {
            "crop_id": cropped["json"]["crops"][0]["id"],
            "typed_name": "Pat Lee",
            "party_id": "DEM",
        },
        actor="party-a",
    )
    print("seeded cure desk")


if __name__ == "__main__":
    main()
