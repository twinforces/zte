"""Boring Image Rectangles hashes stored file bytes and copies a rectangle. It does not classify marks."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BIR = ROOT / "services" / "counters" / "boring-image-rectangles"
BIN = BIR / "build" / "zte-boring-rects"
SRC = BIR / "rects.cpp"


def _ensure_binary() -> Path:
    if shutil.which("clang++") is None and shutil.which("g++") is None:
        pytest.skip("clang++/g++ missing")
    if (not BIN.is_file()) or SRC.stat().st_mtime > BIN.stat().st_mtime:
        subprocess.run(["/bin/sh", str(BIR / "build.sh")], check=True, cwd=ROOT)
    assert BIN.is_file()
    return BIN


def test_sha256_matches_hashlib(tmp_path: Path) -> None:
    path = tmp_path / "blob.bin"
    path.write_bytes(b"zte-boring-rects-fixture\n" + bytes(range(64)))
    expect = hashlib.sha256(path.read_bytes()).hexdigest()
    bin_path = _ensure_binary()
    out = subprocess.check_output([str(bin_path), "--sha256", str(path)], text=True)
    assert out.strip() == expect
    src = SRC.read_text(encoding="utf-8")
    assert "No mark classification" in src
    assert "No JPEG decode" in src
    low = src.lower()
    assert "libjpeg" not in low
    assert "#include <jpeglib" not in low


def test_copy_rect_writes_pgm(tmp_path: Path) -> None:
    raster = bytes(range(12))
    path = tmp_path / "gray.bin"
    path.write_bytes(raster)
    bin_path = _ensure_binary()
    out = subprocess.check_output(
        [str(bin_path), "--copy-rect", str(path), "4", "1", "1", "2", "2"]
    )
    header, pixels = out.split(b"\n255\n", 1)
    assert header == b"P5\n2 2"
    assert pixels == bytes([5, 6, 9, 10])
    bad = subprocess.run(
        [str(bin_path), "--copy-rect", str(path), "4", "3", "0", "2", "1"],
        capture_output=True,
    )
    assert bad.returncode == 1
