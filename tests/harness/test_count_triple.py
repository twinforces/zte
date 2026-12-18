"""Count-triple DETECTED: occupancy agreement, no silent average.

Live C++/Go/Rust on mayor fixtures. A flipped third report is DETECTED.
IRL shirt / sole-office are not tests.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest

from agree import compare_occupancy
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot
from wire_fixtures import fixture_suite

ROOT = Path(__file__).resolve().parents[2]
BINS = {
    "cpp": ROOT / "services" / "counters" / "cpp" / "build" / "zte-counter-cpp",
    "go": ROOT / "services" / "counters" / "go" / "build" / "zte-counter-go",
    "rust": ROOT
    / "services"
    / "counters"
    / "rust"
    / "target"
    / "release"
    / "zte-counter-rust",
}
BUILD = {
    "cpp": ROOT / "services" / "counters" / "cpp" / "build.sh",
    "go": ROOT / "services" / "counters" / "go" / "build.sh",
    "rust": ROOT / "services" / "counters" / "rust" / "build.sh",
}


def _mayor_spec():
    return {
        "ballot_style_id": "style-fixtures",
        "printed_code": "U-FIX-1",
        "title": "Fixture Municipal 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🦊"},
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
                        "sequence": ["🦊", "💀"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada Lovelace",
                        "party_id": "a",
                        "sequence": ["🦊", "🎃"],
                    },
                ],
            }
        ],
    }


def _need(name: str) -> Path:
    path = BINS[name]
    if path.is_file():
        return path
    tools = {
        "cpp": shutil.which("clang++") or shutil.which("g++") or shutil.which("cmake"),
        "go": shutil.which("go"),
        "rust": shutil.which("cargo"),
    }
    if not tools[name]:
        pytest.skip(f"{name} toolchain missing")
    subprocess.run(["/bin/sh", str(BUILD[name])], check=True, cwd=ROOT)
    assert path.is_file()
    return path


def _flip_one_mark(wire: dict) -> dict:
    out = deepcopy(wire)
    for m in out["marks"]:
        if m["state"] == "mark":
            m["state"] = "no_mark"
            return out
        if m["option_id"] == "dan":
            m["state"] = "mark"
            return out
    out["marks"][0]["state"] = "mark"
    return out


def test_matching_occupancy_reports_agree() -> None:
    wire = {
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": "ada", "state": "no_mark"},
            {"option_id": "dan", "state": "mark"},
        ],
    }
    reports = [
        {"counter_id": "cpp", "wires": [wire]},
        {"counter_id": "go", "wires": [deepcopy(wire)]},
        {"counter_id": "rust", "wires": [deepcopy(wire)]},
    ]
    out = compare_occupancy(reports, image_set_id="set-1", decided_at="2026-12-16T00:00:00Z")
    assert out["disagreement"] is None
    assert out["agreement"]["@type"] == "ZTE.CounterAgreement"
    assert out["agreement"]["status"] == "agreed"
    assert out["agreement"]["counter_ids"] == ["cpp", "go", "rust"]


def test_one_flipped_occupancy_is_detected() -> None:
    """Catalog: one counter under-counts / flips a box → DETECTED. No average."""
    wire = {
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": "ada", "state": "no_mark"},
            {"option_id": "dan", "state": "mark"},
        ],
    }
    bad = _flip_one_mark(wire)
    assert (bad["marks"] != wire["marks"])
    out = compare_occupancy(
        [
            {"counter_id": "cpp", "wires": [wire]},
            {"counter_id": "go", "wires": [deepcopy(wire)]},
            {"counter_id": "rust", "wires": [bad]},
        ],
        image_set_id="set-flip",
        decided_at="2026-12-16T00:00:01Z",
    )
    assert out["agreement"]["status"] == "disagreed"
    ev = out["disagreement"]
    assert ev["@type"] == "ZTE.CounterDisagreement"
    assert ev["image_set_id"] == "set-flip"
    assert "no silent average" in ev["summary"]
    assert set(ev["counter_ids"]) == {"cpp", "go", "rust"}
    assert "marks" not in ev
    assert "winner" not in ev


def test_live_cpp_go_rust_agree_on_mayor_suite(tmp_path: Path) -> None:
    book, errors = layout_ballot(_mayor_spec())
    assert errors == []
    suite = fixture_suite(book, {"mayor": 1})
    regions = [
        {
            "option_id": r["option_id"],
            "contest_id": r["contest_id"],
            "x": r["x"],
            "y": r["y"],
            "width": r["width"],
            "height": r["height"],
        }
        for face in book["faces"]
        for r in face["selection_regions"]
    ]
    geo = tmp_path / "geometry.json"
    geo.write_text(json.dumps({"regions": regions}), encoding="utf-8")
    threshold = os.environ.get("ZTE_MARK_FILL_THRESHOLD", "0.10")
    reports = []
    for name in ("cpp", "go", "rust"):
        binary = _need(name)
        wires = []
        for i, fx in enumerate(suite):
            png = tmp_path / f"{name}-{i}.png"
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
                    threshold,
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            wires.append(json.loads(proc.stdout))
        reports.append({"counter_id": name, "wires": wires})
    out = compare_occupancy(reports, image_set_id="mayor-occupancy")
    assert out["disagreement"] is None
    assert out["agreement"]["status"] == "agreed"
