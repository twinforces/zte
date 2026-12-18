"""C++ / Go / Rust virtual shuffle must match Python order and hash."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from virtual_shuffle import virtual_shuffle

ROOT = Path(__file__).resolve().parents[2]
BINS = {
    "cpp": ROOT / "services" / "counting" / "shuffle" / "cpp" / "build" / "zte-shuffle-cpp",
    "go": ROOT / "services" / "counting" / "shuffle" / "go" / "build" / "zte-shuffle-go",
    "rust": ROOT
    / "services"
    / "counting"
    / "shuffle"
    / "rust"
    / "target"
    / "release"
    / "zte-shuffle-rust",
}
BUILD = {
    "cpp": ROOT / "services" / "counting" / "shuffle" / "cpp" / "build.sh",
    "go": ROOT / "services" / "counting" / "shuffle" / "go" / "build.sh",
    "rust": ROOT / "services" / "counting" / "shuffle" / "rust" / "build.sh",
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


def test_polyglot_shuffle_matches_python() -> None:
    items = ["sheet-a", "sheet-b", "sheet-c", "sheet-d", "sheet-e"]
    py = virtual_shuffle(
        items,
        seed="seed-1",
        counter_id="cpp",
        image_set_id="set-1",
        shuffled_at="2026-12-16T00:00:00Z",
    )
    payload = {
        "seed": "seed-1",
        "counter_id": "cpp",
        "image_set_id": "set-1",
        "shuffled_at": "2026-12-16T00:00:00Z",
        "items": items,
    }
    for name in ("cpp", "go", "rust"):
        proc = subprocess.run(
            [str(_need(name))],
            input=json.dumps(payload),
            check=True,
            capture_output=True,
            text=True,
        )
        out = json.loads(proc.stdout)
        assert out["record"]["order"] == py["record"]["order"]
        assert out["record"]["order_sha256"] == py["record"]["order_sha256"]
        assert out["items"] == py["items"]
