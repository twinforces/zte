"""Go/Rust scanning CQRS HTTP. Python remains the harness."""

from __future__ import annotations

import hashlib

import httpx
import pytest

from hopper import permute
from native_cqrs import ROOT, need_bin, spawn

# 1x1 PNG
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082"
)
PNG_B = PNG + b"\x00"

BINS = {
    "go": (
        ROOT / "services" / "capture" / "http-go" / "build" / "zte-capture-go",
        ROOT / "services" / "capture" / "http-go" / "build.sh",
        "go",
    ),
    "rust": (
        ROOT / "services" / "capture" / "http-rust" / "target" / "release" / "zte-capture-rust",
        ROOT / "services" / "capture" / "http-rust" / "build.sh",
        "cargo",
    ),
}


@pytest.fixture(params=["go", "rust"])
def cap(request):
    path, build, tool = BINS[request.param]
    binary = need_bin(path, build, tool)
    yield from spawn(binary)


def _cmd(base: str, name: str, body: dict) -> httpx.Response:
    return httpx.post(f"{base}/commands/{name}", json={"body": body}, timeout=5)


def test_health_xml_hard_delete(cap: str) -> None:
    h = httpx.get(f"{cap}/health", timeout=5).json()
    assert h["ok"] is True
    assert h["service"] == "capture"
    assert h["runtime"] in ("go", "rust")
    assert h["imaging"] == "lab-hopper"
    bad = _cmd(cap, "HardDeleteVoter", {"id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = httpx.post(
        f"{cap}/commands/ScanNext",
        content=b"<scan/>",
        headers={"Content-Type": "application/xml"},
        timeout=5,
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"


def test_png_hopper_scan_and_shuffle(cap: str) -> None:
    a = httpx.put(f"{cap}/objects", content=PNG, headers={"Content-Type": "image/png"}, timeout=5)
    b = httpx.put(f"{cap}/objects", content=PNG_B, headers={"Content-Type": "image/png"}, timeout=5)
    assert a.status_code == 200
    sha_a = a.json()["png_sha256"]
    sha_b = b.json()["png_sha256"]
    assert sha_a == hashlib.sha256(PNG).hexdigest()
    load = _cmd(cap, "LoadLabHopper", {"png_sha256s": [sha_a, sha_b]})
    assert load.status_code == 200
    shuf = _cmd(cap, "ShuffleLabHopper", {"seed": "lab-1"})
    assert shuf.status_code == 200
    expect = [hashlib.sha256(p).hexdigest() for p in permute([PNG, PNG_B], "lab-1")]
    assert shuf.json()["order"] == expect
    scan = _cmd(cap, "ScanNext", {"source": "lab"})
    assert scan.status_code == 200
    body = scan.json()["body"]
    assert body["@type"] == "ZTE.ImageCapture"
    assert "total" not in body
    listed = httpx.get(f"{cap}/queries/ListCaptures", timeout=5)
    assert listed.headers.get("cache-control") == "no-store"
    assert len(listed.json()["body"]["captures"]) == 1
    _cmd(cap, "ScanNext", {"source": "lab"})
    empty2 = _cmd(cap, "ScanNext", {"source": "lab"})
    assert empty2.status_code == 409
    assert empty2.json()["code"] == "hopper_empty"


def test_door_logs(cap: str) -> None:
    assert _cmd(cap, "RecordCheckIn", {"person_id": "p1"}).status_code == 200
    issued = _cmd(cap, "RecordBallotIssued", {"person_id": "p1", "printed_code": "U-1"})
    assert issued.status_code == 200
    unused = _cmd(cap, "RecordUnusedStock", {"count": 10})
    assert unused.status_code == 200
    close = httpx.get(f"{cap}/queries/PrecinctClose", timeout=5).json()["body"]
    assert close["people"]["checked_in"] == 1
    assert close["sheets"]["supplied"] == 1
    assert close["sheets"]["unused"] == 10
