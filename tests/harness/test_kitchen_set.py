"""Twelve kitchen scans (10 issued + poison pack) belong in this set."""

from __future__ import annotations

from pathlib import Path

import pytest

from kitchen_set import load_manifest, load_pngs, write_kitchen_set
from object_store import sha256_hex
from stray import detect_stray
from wire_read import png_to_wire


def test_write_kitchen_set_roundtrip(tmp_path: Path) -> None:
    a = b"\x89PNG\r\n\x1a\n" + b"pass-a"
    b = b"\x89PNG\r\n\x1a\n" + b"pass-b"
    sha_a = sha256_hex(a)
    sha_b = sha256_hex(b)
    man = write_kitchen_set(
        tmp_path,
        captures=[
            {"png_sha256": sha_a, "scanner_role": "a", "device_id": "escl"},
            {"png_sha256": sha_b, "scanner_role": "b", "device_id": "escl"},
        ],
        png_by_sha={sha_a: a, sha_b: b},
        image_set={"@type": "ZTE.ImageSet", "commitments": []},
    )
    assert man["count"] == 2
    loaded = load_pngs(tmp_path)
    assert [row["scanner_role"] for row, _ in loaded] == ["a", "b"]
    assert loaded[0][1] == a
    assert loaded[1][1] == b


def test_repo_kitchen_set_is_empty_until_ingest() -> None:
    man = load_manifest()
    assert man["@type"] == "ZTE.KitchenScanSet"
    assert man.get("count", 0) == len(man.get("captures") or [])


@pytest.mark.skipif(
    load_manifest().get("count", 0) < 1,
    reason="no kitchen platen PNGs yet; run ten_ballot.py ingest after the 12-sheet scan",
)
def test_kitchen_scans_replay_as_camera_evidence() -> None:
    """Live Epson bytes. Occupancy suite is a different set."""
    import json

    dest = Path(__file__).resolve().parent / "kitchen"
    book_path = dest / "book.json"
    if not book_path.is_file():
        pytest.skip("kitchen set has PNGs but no book.json")
    book = json.loads(book_path.read_text())
    assert book.get("faces")
    for row, png in load_pngs():
        assert png.startswith(b"\x89PNG")
        assert sha256_hex(png) == row["png_sha256"]
        wire = png_to_wire(png, book)
        assert wire["@type"] == "ZTE.WireBallot"
        detect_stray(png, book, wire["ballot_id"])
