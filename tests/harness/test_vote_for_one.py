"""Vote-for-1 most-filled inside each counter. Occupancy suite stays occupancy."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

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


def _rebuild(name: str) -> Path:
    tools = {
        "cpp": shutil.which("clang++") or shutil.which("g++") or shutil.which("cmake"),
        "go": shutil.which("go"),
        "rust": shutil.which("cargo"),
    }
    if not tools[name]:
        pytest.skip(f"{name} toolchain missing")
    subprocess.run(["/bin/sh", str(BUILD[name])], check=True, cwd=ROOT)
    path = BINS[name]
    assert path.is_file()
    return path


def _regions(book: dict) -> list[dict]:
    return [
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


def _run(binary: Path, png: Path, geo: Path, ballot_id: str) -> dict:
    proc = subprocess.run(
        [
            str(binary),
            "--png",
            str(png),
            "--geometry",
            str(geo),
            "--ballot-id",
            ballot_id,
            "--threshold",
            os.environ.get("ZTE_MARK_FILL_THRESHOLD", "0.10"),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(proc.stdout)


def _paint_inner_dots(png: bytes, region: dict, step: int = 4) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    px = im.load()
    x, y, w, h = region["x"], region["y"], region["width"], region["height"]
    cx = x + w / 2.0
    cy = y + h / 2.0
    rx = w / 2.0
    ry = h / 2.0
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            nx = (xx + 0.5 - cx) / rx
            ny = (yy + 0.5 - cy) / ry
            if nx * nx + ny * ny > 0.25:
                continue
            if (xx + yy) % step == 0:
                px[xx, yy] = 0
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_vote_for_one_tie_keeps_overvote_bits(tmp_path: Path) -> None:
    book, errors = layout_ballot(_mayor_spec())
    assert errors == []
    suite = fixture_suite(book, {"mayor": 1})
    both = next(
        fx
        for fx in suite
        if sum(m["state"] == "mark" for m in fx["wire"]["marks"]) == 2
        and any(m["option_id"] == "dan" and m["state"] == "mark" for m in fx["wire"]["marks"])
        and any(m["option_id"] == "ada" and m["state"] == "mark" for m in fx["wire"]["marks"])
    )
    geo = tmp_path / "geometry.json"
    geo.write_text(
        json.dumps({"vote_for": {"mayor": 1}, "regions": _regions(book)}),
        encoding="utf-8",
    )
    png = tmp_path / "both.png"
    png.write_bytes(both["png"])
    for name in ("cpp", "go", "rust"):
        got = _run(_rebuild(name), png, geo, both["wire"]["ballot_id"])
        states = {m["option_id"]: m["state"] for m in got["marks"]}
        assert states["dan"] == "mark"
        assert states["ada"] == "mark"


def test_vote_for_one_stray_loses_to_full_oval(tmp_path: Path) -> None:
    book, errors = layout_ballot(_mayor_spec())
    assert errors == []
    suite = fixture_suite(book, {"mayor": 1})
    dan_only = next(
        fx
        for fx in suite
        if sum(m["state"] == "mark" for m in fx["wire"]["marks"]) == 1
        and any(m["option_id"] == "dan" and m["state"] == "mark" for m in fx["wire"]["marks"])
    )
    ada = next(r for r in _regions(book) if r["option_id"] == "ada")
    png = tmp_path / "stray.png"
    png.write_bytes(_paint_inner_dots(dan_only["png"], ada, step=4))
    geo = tmp_path / "geometry.json"
    geo.write_text(
        json.dumps({"vote_for": {"mayor": 1}, "regions": _regions(book)}),
        encoding="utf-8",
    )
    for name in ("cpp", "go", "rust"):
        got = _run(_rebuild(name), png, geo, dan_only["wire"]["ballot_id"])
        states = {m["option_id"]: m["state"] for m in got["marks"]}
        assert states["dan"] == "mark"
        assert states["ada"] == "no_mark"
        assert states["mayor:write-in"] == "no_mark"
