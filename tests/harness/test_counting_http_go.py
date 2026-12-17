"""Go counting CQRS HTTP under load. Python remains the harness."""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
import time
from copy import deepcopy
from pathlib import Path

import httpx
import pytest

from occupancy import occupancy_wires_doc
from virtual_shuffle import virtual_shuffle

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "services" / "counting" / "http-go" / "build" / "zte-counting-go"
BUILD = ROOT / "services" / "counting" / "http-go" / "build.sh"

WIRE = {
    "ballot_id": "U-FIX-1",
    "marks": [
        {"option_id": "ada", "state": "no_mark"},
        {"option_id": "dan", "state": "mark"},
    ],
}


def _need() -> Path:
    if BIN.is_file():
        return BIN
    if not shutil.which("go"):
        pytest.skip("go toolchain missing")
    subprocess.run(["/bin/sh", str(BUILD)], check=True, cwd=ROOT)
    assert BIN.is_file()
    return BIN


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def counting_go():
    port = _free_port()
    proc = subprocess.Popen(
        [str(_need()), "-listen", f"127.0.0.1:{port}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    ready = False
    deadline = time.time() + 8
    while time.time() < deadline:
        line = proc.stdout.readline() if proc.stdout else ""
        if line.startswith("READY"):
            ready = True
            break
        if proc.poll() is not None:
            err = proc.stderr.read() if proc.stderr else ""
            pytest.fail(f"go counting exited: {err}")
    if not ready:
        proc.kill()
        pytest.fail("go counting never printed READY")
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()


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


def test_go_health_xml_hard_delete(counting_go: str) -> None:
    h = httpx.get(f"{counting_go}/health", timeout=5).json()
    assert h["ok"] is True
    assert h["service"] == "counting"
    assert h["runtime"] == "go"
    bad = _cmd(counting_go, "HardDeleteVoter", {"id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = httpx.post(
        f"{counting_go}/commands/RecordCounterReport",
        content=b"<cvr/>",
        headers={"Content-Type": "application/xml"},
        timeout=5,
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"


def test_go_occupancy_agreement_matches_python_hash(counting_go: str) -> None:
    for cid in ("cpp", "go", "rust"):
        r = _cmd(counting_go, "RecordCounterReport", _report(cid))
        assert r.status_code == 200, r.text
    agr = httpx.get(f"{counting_go}/queries/CounterAgreement", params={"id": "set-1"}, timeout=5)
    assert agr.status_code == 200
    body = agr.json()["body"]
    assert body["status"] == "agreed"
    expect = occupancy_wires_doc("set-1", [WIRE])
    assert body["occupancy_sha256"] == expect["wires_sha256"]
    wires = httpx.get(f"{counting_go}/queries/OccupancyWires", params={"id": "set-1"}, timeout=5)
    assert wires.status_code == 200
    assert wires.json()["body"]["wires_sha256"] == expect["wires_sha256"]
    assert wires.headers.get("cache-control") == "no-store"


def test_go_occupancy_disagreement_no_average(counting_go: str) -> None:
    assert _cmd(counting_go, "RecordCounterReport", _report("cpp")).status_code == 200
    assert _cmd(counting_go, "RecordCounterReport", _report("go")).status_code == 200
    third = _cmd(counting_go, "RecordCounterReport", _report("rust", flip=True))
    assert third.status_code == 409
    assert third.json()["code"] == "counter_disagreement"
    assert "winner" not in json.dumps(third.json())
    occ = httpx.get(f"{counting_go}/queries/OccupancyWires", params={"id": "set-1"}, timeout=5)
    assert occ.status_code == 409
    assert occ.json()["code"] == "counter_disagreement"


def test_go_shuffle_matches_python(counting_go: str) -> None:
    items = ["sheet-a", "sheet-b", "sheet-c", "sheet-d", "sheet-e"]
    py = virtual_shuffle(
        items,
        seed="seed-1",
        counter_id="cpp",
        image_set_id="set-1",
        shuffled_at="2026-12-16T00:00:00Z",
    )
    r = _cmd(
        counting_go,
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
