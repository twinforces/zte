"""Go/Rust counting CQRS HTTP under load. Python is tests only."""

from __future__ import annotations

import base64
import json
from copy import deepcopy

import httpx
import pytest

from native_cqrs import ROOT, need_bin, spawn
from occupancy import occupancy_wires_doc
from virtual_shuffle import virtual_shuffle

WIRE = {
    "ballot_id": "U-FIX-1",
    "marks": [
        {"option_id": "ada", "state": "no_mark"},
        {"option_id": "dan", "state": "mark"},
    ],
}

BINS = {
    "go": (
        ROOT / "services" / "counting" / "http-go" / "build" / "zte-counting-go",
        ROOT / "services" / "counting" / "http-go" / "build.sh",
        "go",
    ),
    "rust": (
        ROOT / "services" / "counting" / "http-rust" / "target" / "release" / "zte-counting-rust",
        ROOT / "services" / "counting" / "http-rust" / "build.sh",
        "cargo",
    ),
}


@pytest.fixture(params=["go", "rust"])
def counting(request):
    path, build, tool = BINS[request.param]
    yield from spawn(need_bin(path, build, tool))


def _cmd(base: str, name: str, body: dict, headers: dict | None = None) -> httpx.Response:
    return httpx.post(
        f"{base}/commands/{name}",
        json={"body": body},
        headers=headers,
        timeout=5,
    )


def _report(counter_id: str, set_id: str = "set-1", *, flip: bool = False) -> dict:
    wire = deepcopy(WIRE)
    if flip:
        for m in wire["marks"]:
            if m["option_id"] == "dan":
                m["state"] = "no_mark"
    return {"counter_id": counter_id, "image_set_id": set_id, "wires": [wire]}


def test_health_xml_hard_delete(counting: str) -> None:
    h = httpx.get(f"{counting}/health", timeout=5).json()
    assert h["ok"] is True
    assert h["service"] == "counting"
    assert h["runtime"] in ("go", "rust")
    bad = _cmd(counting, "HardDeleteVoter", {"id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = httpx.post(
        f"{counting}/commands/RecordCounterReport",
        content=b"<cvr/>",
        headers={"Content-Type": "application/xml"},
        timeout=5,
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"


def test_occupancy_agreement_matches_python_hash(counting: str) -> None:
    for cid in ("cpp", "go", "rust"):
        r = _cmd(counting, "RecordCounterReport", _report(cid))
        assert r.status_code == 200, r.text
    agr = httpx.get(f"{counting}/queries/CounterAgreement", params={"id": "set-1"}, timeout=5)
    assert agr.status_code == 200
    body = agr.json()["body"]
    assert body["status"] == "agreed"
    expect = occupancy_wires_doc("set-1", [WIRE])
    assert body["occupancy_sha256"] == expect["wires_sha256"]
    wires = httpx.get(f"{counting}/queries/OccupancyWires", params={"id": "set-1"}, timeout=5)
    assert wires.status_code == 200
    assert wires.json()["body"]["wires_sha256"] == expect["wires_sha256"]
    assert wires.headers.get("cache-control") == "no-store"


def test_occupancy_disagreement_no_average(counting: str) -> None:
    assert _cmd(counting, "RecordCounterReport", _report("cpp")).status_code == 200
    assert _cmd(counting, "RecordCounterReport", _report("go")).status_code == 200
    third = _cmd(counting, "RecordCounterReport", _report("rust", flip=True))
    assert third.status_code == 409
    assert third.json()["code"] == "counter_disagreement"
    assert "winner" not in json.dumps(third.json())
    occ = httpx.get(f"{counting}/queries/OccupancyWires", params={"id": "set-1"}, timeout=5)
    assert occ.status_code == 409
    assert occ.json()["code"] == "counter_disagreement"


def test_shuffle_matches_python(counting: str) -> None:
    items = ["sheet-a", "sheet-b", "sheet-c", "sheet-d", "sheet-e"]
    py = virtual_shuffle(
        items,
        seed="seed-1",
        counter_id="cpp",
        image_set_id="set-1",
        shuffled_at="2026-12-16T00:00:00Z",
    )
    r = _cmd(
        counting,
        "RecordVirtualShuffle",
        {
            "seed": "seed-1",
            "counter_id": "cpp",
            "image_set_id": "set-1",
            "shuffled_at": "2026-12-16T00:00:00Z",
            "items": items,
        },
    )
    assert r.status_code == 200, r.text
    rec = r.json()["body"]
    assert rec["order"] == py["record"]["order"]
    assert rec["order_sha256"] == py["record"]["order_sha256"]


PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082"
)

BOOK = {
    "faces": [
        {
            "page": 1,
            "write_in_boxes": [
                {
                    "option_id": "mayor:write-in",
                    "contest_id": "mayor",
                    "x": 0,
                    "y": 0,
                    "width": 1,
                    "height": 1,
                }
            ],
        }
    ]
}


def _wire(*marked: str) -> dict:
    ids = ["ada", "dan", "mayor:write-in"]
    return {
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": oid, "state": "mark" if oid in marked else "no_mark"}
            for oid in ids
        ],
    }


def test_writein_crop_and_humans(counting: str) -> None:
    empty = _cmd(
        counting,
        "CropOccupiedWriteIns",
        {
            "book": BOOK,
            "wire": _wire("dan"),
            "png_base64": base64.b64encode(PNG).decode(),
        },
    )
    assert empty.status_code == 200, empty.text
    assert empty.json()["crops"] == []
    cropped = _cmd(
        counting,
        "CropOccupiedWriteIns",
        {
            "book": BOOK,
            "wire": _wire("mayor:write-in"),
            "png_base64": base64.b64encode(PNG).decode(),
        },
    )
    assert cropped.status_code == 200, cropped.text
    crops = cropped.json()["crops"]
    assert len(crops) == 1
    cid = crops[0]["id"]
    png = httpx.get(f"{counting}/writein-crops/{cid}", timeout=5)
    assert png.status_code == 200
    assert png.headers["content-type"].startswith("image/png")
    agree = _cmd(
        counting,
        "RecordWriteInMarks",
        {
            "crop_id": cid,
            "registered": ["ada", "not_on_list"],
            "marks": [
                {"actor_id": "a", "choice": "ada"},
                {"actor_id": "b", "choice": "ada"},
            ],
        },
    )
    assert agree.status_code == 200, agree.text
    assert agree.json()["body"]["status"] == "agreed"
    assert agree.json()["body"]["choice"] == "ada"
    listed = httpx.get(f"{counting}/queries/WriteInMarks", params={"id": cid}, timeout=5)
    assert listed.status_code == 200
    cid2 = _cmd(
        counting,
        "CropOccupiedWriteIns",
        {
            "book": BOOK,
            "wire": _wire("mayor:write-in"),
            "png_base64": base64.b64encode(PNG).decode(),
        },
    ).json()["crops"][0]["id"]
    split = _cmd(
        counting,
        "RecordWriteInMarks",
        {
            "crop_id": cid2,
            "registered": ["ada", "not_on_list"],
            "marks": [
                {"actor_id": "a", "choice": "ada"},
                {"actor_id": "b", "choice": "not_on_list"},
            ],
        },
    )
    assert split.status_code == 409
    assert split.json()["code"] == "writein_disagreement"
    assert "majority" in split.json()["message"]
