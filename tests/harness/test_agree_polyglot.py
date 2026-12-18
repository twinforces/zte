"""C++ / Go / Rust occupancy agreement must match Python. No average."""

from __future__ import annotations

import json
import shutil
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest

from agree import compare_occupancy

ROOT = Path(__file__).resolve().parents[2]
BINS = {
    "cpp": ROOT / "services" / "counting" / "agree" / "cpp" / "build" / "zte-agree-cpp",
    "go": ROOT / "services" / "counting" / "agree" / "go" / "build" / "zte-agree-go",
    "rust": ROOT
    / "services"
    / "counting"
    / "agree"
    / "rust"
    / "target"
    / "release"
    / "zte-agree-rust",
}
BUILD = {
    "cpp": ROOT / "services" / "counting" / "agree" / "cpp" / "build.sh",
    "go": ROOT / "services" / "counting" / "agree" / "go" / "build.sh",
    "rust": ROOT / "services" / "counting" / "agree" / "rust" / "build.sh",
}


def _need(name: str) -> Path:
    path = BINS[name]
    if path.is_file():
        return path
    tools = {
        "cpp": shutil.which("clang++") or shutil.which("g++"),
        "go": shutil.which("go"),
        "rust": shutil.which("cargo"),
    }
    if not tools[name]:
        pytest.skip(f"{name} toolchain missing")
    subprocess.run(["/bin/sh", str(BUILD[name])], check=True, cwd=ROOT)
    assert path.is_file()
    return path


def _payload(reports: list[dict], set_id: str, stamp: str) -> dict:
    return {
        "image_set_id": set_id,
        "decided_at": stamp,
        "reports": reports,
    }


def _run(name: str, payload: dict) -> dict:
    binary = _need(name)
    proc = subprocess.run(
        [str(binary)],
        input=json.dumps(payload),
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(proc.stdout)


WIRE = {
    "ballot_id": "U-FIX-1",
    "marks": [
        {"option_id": "ada", "state": "no_mark"},
        {"option_id": "dan", "state": "mark"},
    ],
}


def test_polyglot_agreement_matches_python() -> None:
    reports = [
        {"counter_id": "cpp", "wires": [deepcopy(WIRE)]},
        {"counter_id": "go", "wires": [deepcopy(WIRE)]},
        {"counter_id": "rust", "wires": [deepcopy(WIRE)]},
    ]
    payload = _payload(reports, "set-1", "2026-12-16T00:00:00Z")
    py = compare_occupancy(
        reports, image_set_id="set-1", decided_at="2026-12-16T00:00:00Z"
    )
    for name in ("cpp", "go", "rust"):
        out = _run(name, payload)
        assert out["agreement"]["status"] == "agreed"
        assert out["disagreement"] is None
        assert out["agreement"]["@type"] == py["agreement"]["@type"]
        assert out["agreement"]["image_set_id"] == py["agreement"]["image_set_id"]
        assert out["agreement"]["counter_ids"] == py["agreement"]["counter_ids"]
        assert out["agreement"]["decided_at"] == py["agreement"]["decided_at"]


def test_polyglot_disagreement_matches_python() -> None:
    bad = deepcopy(WIRE)
    bad["marks"][1]["state"] = "no_mark"
    reports = [
        {"counter_id": "cpp", "wires": [deepcopy(WIRE)]},
        {"counter_id": "go", "wires": [deepcopy(WIRE)]},
        {"counter_id": "rust", "wires": [bad]},
    ]
    payload = _payload(reports, "set-flip", "2026-12-16T00:00:01Z")
    py = compare_occupancy(
        reports, image_set_id="set-flip", decided_at="2026-12-16T00:00:01Z"
    )
    for name in ("cpp", "go", "rust"):
        out = _run(name, payload)
        assert out["agreement"]["status"] == "disagreed"
        assert out["disagreement"]["@type"] == py["disagreement"]["@type"]
        assert out["disagreement"]["summary"] == py["disagreement"]["summary"]
        assert "marks" not in out["disagreement"]
        assert "winner" not in out["disagreement"]
