"""Go load cannon against election-day hot paths. Python is correctness only."""

from __future__ import annotations

import json
import subprocess

import httpx
import pytest

from native_cqrs import ROOT, need_bin, spawn

LOAD = (
    ROOT / "services" / "load" / "go" / "build" / "zte-load",
    ROOT / "services" / "load" / "go" / "build.sh",
    "go",
)

COUNTING = (
    ROOT / "services" / "counting" / "http-go" / "build" / "zte-counting-go",
    ROOT / "services" / "counting" / "http-go" / "build.sh",
    "go",
)

CAPTURE = (
    ROOT / "services" / "capture" / "http-go" / "build" / "zte-capture-go",
    ROOT / "services" / "capture" / "http-go" / "build.sh",
    "go",
)

REG = (
    ROOT / "services" / "registration" / "http-go" / "build" / "zte-registration-go",
    ROOT / "services" / "registration" / "http-go" / "build.sh",
    "go",
)


def _load() -> str:
    return str(need_bin(*LOAD))


def _run(url: str, scenario: str, n: int = 24, c: int = 8) -> dict:
    out = subprocess.check_output(
        [_load(), "-url", url, "-scenario", scenario, "-n", str(n), "-c", str(c)],
        text=True,
        timeout=30,
    )
    return json.loads(out)


@pytest.fixture
def counting_go():
    yield from spawn(need_bin(*COUNTING))


@pytest.fixture
def capture_go():
    yield from spawn(need_bin(*CAPTURE))


@pytest.fixture
def registration_go():
    yield from spawn(need_bin(*REG))


def test_counting_load_error_rate_is_zero(counting_go: str) -> None:
    summary = _run(counting_go, "counting")
    assert summary["scenario"] == "counting"
    assert summary["requests"] == 24 * 4
    assert summary["errors"] == 0
    assert summary["error_rate"] == 0
    assert summary["rps"] > 0
    snap = httpx.get(f"{counting_go}/metrics", timeout=5).json()["body"]["meters"]
    assert snap["command.RecordCounterReport"]["count"] == 24 * 3
    assert snap["command.RecordCounterReport"]["error_rate"] == 0
    assert snap["query.CounterAgreement"]["count"] == 24
    blob = json.dumps(snap)
    assert "set-" not in blob


def test_capture_door_load(capture_go: str) -> None:
    summary = _run(capture_go, "capture-door", n=16, c=4)
    assert summary["errors"] == 0
    assert summary["error_rate"] == 0
    assert summary["requests"] == 16 * 2


def test_capture_scan_load(capture_go: str) -> None:
    summary = _run(capture_go, "capture-scan", n=8, c=4)
    assert summary["errors"] == 0, summary
    assert summary["error_rate"] == 0


def test_registration_read_load(registration_go: str) -> None:
    summary = _run(registration_go, "registration-read", n=32, c=8)
    assert summary["errors"] == 0
    assert summary["error_rate"] == 0
    assert summary["requests"] == 32 * 2
