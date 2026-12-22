"""First C++ counter vs mayor occupancy PNG suite. Independent classifier."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot
from wire_fixtures import fixture_suite

ROOT = Path(__file__).resolve().parents[2]
CPP = ROOT / "services" / "counters" / "cpp"
BIN = CPP / "build" / "zte-counter-cpp"


def _mayor_spec():
    return {
        "ballot_style_id": "style-fixtures",
        "printed_code": "U-FIX-1",
        "title": "Fixture Municipal 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "vote_for": 1,
                "write_in": True,
                "options": [
                    {
                        "id": "dan",
                        "name": "Dan Sullivan",
                        "party_id": "a",
                        "sequence": ["🐴", "🍎"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada Lovelace",
                        "party_id": "a",
                        "sequence": ["🐴", "⚽"],
                    },
                ],
            }
        ],
    }


def _ensure_binary() -> Path:
    if BIN.is_file():
        return BIN
    if shutil.which("clang++") is None and shutil.which("g++") is None and shutil.which("cmake") is None:
        pytest.skip("clang++/g++ and cmake missing")
    script = CPP / "build.sh"
    subprocess.run(["/bin/sh", str(script)], check=True, cwd=ROOT)
    assert BIN.is_file()
    return BIN


def test_cpp_counter_matches_mayor_occupancy(tmp_path: Path) -> None:
    book, errors = layout_ballot(_mayor_spec())
    assert errors == []
    suite = fixture_suite(book, {"mayor": 1})
    assert len(suite) == 8
    regions = []
    for face in book["faces"]:
        for r in face["selection_regions"]:
            regions.append(
                {
                    "option_id": r["option_id"],
                    "contest_id": r["contest_id"],
                    "x": r["x"],
                    "y": r["y"],
                    "width": r["width"],
                    "height": r["height"],
                }
            )
    geo = tmp_path / "geometry.json"
    geo.write_text(json.dumps({"regions": regions}), encoding="utf-8")
    binary = _ensure_binary()
    for i, fx in enumerate(suite):
        png = tmp_path / f"{i}.png"
        png.write_bytes(fx["png"])
        proc = subprocess.run(
            [
                str(binary),
                "--png",
                str(png),
                "--geometry",
                str(geo),
                "--ballot-id",
                fx["wire"]["ballot_id"],
                "--threshold",
                os.environ.get("ZTE_MARK_FILL_THRESHOLD", "0.10"),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        got = json.loads(proc.stdout)
        assert got["@type"] == "ZTE.WireBallot"
        assert got["ballot_id"] == fx["wire"]["ballot_id"]
        expect = {(m["option_id"], m["state"]) for m in fx["wire"]["marks"]}
        actual = {(m["option_id"], m["state"]) for m in got["marks"]}
        assert actual == expect
