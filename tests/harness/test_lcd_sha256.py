"""C++ LCD hashes stored file bytes. It does not classify marks."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LCD = ROOT / "services" / "counters" / "lcd"
BIN = LCD / "build" / "zte-lcd"


def _ensure_binary() -> Path:
    if BIN.is_file():
        return BIN
    if shutil.which("clang++") is None:
        pytest.skip("clang++ missing")
    subprocess.run(["/bin/sh", str(LCD / "build.sh")], check=True, cwd=ROOT)
    assert BIN.is_file()
    return BIN


def test_lcd_sha256_matches_hashlib(tmp_path: Path) -> None:
    path = tmp_path / "blob.bin"
    path.write_bytes(b"zte-lcd-fixture\n" + bytes(range(64)))
    expect = hashlib.sha256(path.read_bytes()).hexdigest()
    bin_path = _ensure_binary()
    out = subprocess.check_output([str(bin_path), "--sha256", str(path)], text=True)
    assert out.strip() == expect
    src = (LCD / "lcd.cpp").read_text(encoding="utf-8")
    assert "mark" not in src.lower() or "No mark classification" in src
