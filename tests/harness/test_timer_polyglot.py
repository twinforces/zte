"""Go and Rust Timer match Python: interpolated p95, EWMA rates, GET /metrics."""

from __future__ import annotations

import json
import subprocess

import httpx
import pytest

from native_cqrs import ROOT, need_bin, spawn

ONES = ",".join(str(i) for i in range(1, 20))

CLIS = {
    "go": (
        ROOT / "services" / "observability" / "timer" / "go" / "build" / "zte-timer-go",
        ROOT / "services" / "observability" / "timer" / "go" / "build.sh",
        "go",
    ),
    "rust": (
        ROOT / "services" / "observability" / "timer" / "rust" / "target" / "release" / "zte-timer-rust",
        ROOT / "services" / "observability" / "timer" / "rust" / "build.sh",
        "cargo",
    ),
}

HTTP = {
    ("counting", "go"): (
        ROOT / "services" / "counting" / "http-go" / "build" / "zte-counting-go",
        ROOT / "services" / "counting" / "http-go" / "build.sh",
        "go",
    ),
    ("counting", "rust"): (
        ROOT / "services" / "counting" / "http-rust" / "target" / "release" / "zte-counting-rust",
        ROOT / "services" / "counting" / "http-rust" / "build.sh",
        "cargo",
    ),
    ("registration", "go"): (
        ROOT / "services" / "registration" / "http-go" / "build" / "zte-registration-go",
        ROOT / "services" / "registration" / "http-go" / "build.sh",
        "go",
    ),
    ("registration", "rust"): (
        ROOT / "services" / "registration" / "http-rust" / "target" / "release" / "zte-registration-rust",
        ROOT / "services" / "registration" / "http-rust" / "build.sh",
        "cargo",
    ),
    ("capture", "go"): (
        ROOT / "services" / "capture" / "http-go" / "build" / "zte-capture-go",
        ROOT / "services" / "capture" / "http-go" / "build.sh",
        "go",
    ),
    ("capture", "rust"): (
        ROOT / "services" / "capture" / "http-rust" / "target" / "release" / "zte-capture-rust",
        ROOT / "services" / "capture" / "http-rust" / "build.sh",
        "cargo",
    ),
    ("audit", "go"): (
        ROOT / "services" / "audit" / "http-go" / "build" / "zte-audit-go",
        ROOT / "services" / "audit" / "http-go" / "build.sh",
        "go",
    ),
    ("audit", "rust"): (
        ROOT / "services" / "audit" / "http-rust" / "target" / "release" / "zte-audit-rust",
        ROOT / "services" / "audit" / "http-rust" / "build.sh",
        "cargo",
    ),
}


def _cli(lang: str) -> str:
    path, build, tool = CLIS[lang]
    return str(need_bin(path, build, tool))


def _run(lang: str, *args: str) -> str:
    out = subprocess.check_output([_cli(lang), *args], text=True)
    return out.strip()


@pytest.mark.parametrize("lang", ["go", "rust"])
def test_quantile_matches_python(lang: str) -> None:
    assert float(_run(lang, "quantile", "0.95", ONES)) == pytest.approx(18.1)


@pytest.mark.parametrize("lang", ["go", "rust"])
def test_ewma_one_tick_is_two(lang: str) -> None:
    assert float(_run(lang, "ewma", "10")) == pytest.approx(2.0)


@pytest.mark.parametrize("lang", ["go", "rust"])
def test_error_rate_is_ratio(lang: str) -> None:
    assert float(_run(lang, "error-rate", "1", "10")) == pytest.approx(0.1)
    assert float(_run(lang, "error-rate", "0", "0")) == pytest.approx(0.0)


@pytest.mark.parametrize("lang", ["go", "rust"])
def test_meter_name_strips_ids(lang: str) -> None:
    assert _run(lang, "meter", "/commands/CastBallot", "POST") == "command.CastBallot"
    assert _run(lang, "meter", "/queries/Voter/0190deadbeef", "GET") == "query.Voter"
    assert _run(lang, "meter", "/health", "GET") == "get.health"


@pytest.mark.parametrize("lang", ["go", "rust"])
def test_actor_id_is_hostname_shaped(lang: str) -> None:
    assert _run(lang, "actor", "gov-key-1") == "gov-key-1"
    assert _run(lang, "actor", "not a key") == ""
    assert _run(lang, "actor", "a" * 129) == ""


@pytest.fixture(params=list(HTTP))
def native_http(request):
    path, build, tool = HTTP[request.param]
    yield from spawn(need_bin(path, build, tool))


def test_metrics_snapshot_and_error_count(native_http: str) -> None:
    base = native_http
    health = httpx.get(f"{base}/health", timeout=5)
    assert health.status_code == 200
    missing = httpx.get(f"{base}/queries/DoesNotExist", timeout=5)
    assert missing.status_code == 404
    snap = httpx.get(f"{base}/metrics", timeout=5)
    assert snap.status_code == 200
    assert snap.headers.get("cache-control") == "no-store"
    body = snap.json()["body"]
    assert body["@type"] == "ZTE.TimerSnapshot"
    meters = body["meters"]
    health_row = meters["get.health"]
    assert health_row["count"] >= 1
    assert "p95" in health_row
    assert "m1_rate" in health_row
    assert "m5_rate" in health_row
    assert "m15_rate" in health_row
    assert health_row["success"] >= 1
    assert health_row["error"] == 0
    assert health_row["error_rate"] == 0
    err = meters["query.DoesNotExist"]
    assert err["count"] >= 1
    assert err["error"] >= 1
    assert err["success"] == 0
    assert err["error_rate"] == 1
    blob = snap.text
    assert "/queries/" not in blob
    assert all("0190" not in name for name in meters)


def test_command_metrics_count_by_piv(native_http: str) -> None:
    base = native_http
    httpx.post(
        f"{base}/commands/DoesNotExist",
        headers={"X-ZTE-Actor-Key-Id": "gov-key-1"},
        json={"body": {}},
        timeout=5,
    )
    httpx.get(
        f"{base}/health",
        headers={"X-ZTE-Actor-Key-Id": "gov-key-1"},
        timeout=5,
    )
    httpx.post(
        f"{base}/commands/DoesNotExist",
        headers={"X-ZTE-Actor-Key-Id": "not a key"},
        json={"body": {}},
        timeout=5,
    )
    meters = httpx.get(f"{base}/metrics", timeout=5).json()["body"]["meters"]
    row = meters["command.DoesNotExist"]
    assert row["by_actor"]["gov-key-1"]["count"] >= 1
    assert "not a key" not in row.get("by_actor", {})
    assert "by_actor" not in meters["get.health"]
    assert all("0190" not in name for name in meters)
