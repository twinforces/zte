"""Marginal-mark queue: fills on the knob, not packed or empty."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from ballot_review import is_marginal, marginal_mark_queue
from observability import MemoryObservabilityDriver

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_marginal", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def test_is_marginal_is_the_knob_not_empty() -> None:
    assert is_marginal(0.10, 0.10)
    assert is_marginal(0.12, 0.10)
    assert not is_marginal(0.0, 0.10)
    assert not is_marginal(1.0, 0.10)
    assert not is_marginal(0.80, 0.10)


def test_marginal_mark_queue_lists_only_near_threshold() -> None:
    reviews = {
        "U-m": {
            "printed_code": "U-m",
            "mark_fill_threshold": 0.10,
            "fills": {"dan": 0.11, "ada": 0.0},
            "status": "open",
        },
        "U-solid": {
            "printed_code": "U-solid",
            "mark_fill_threshold": 0.10,
            "fills": {"dan": 0.9, "ada": 0.0},
            "status": "open",
        },
    }
    q = marginal_mark_queue(reviews)
    assert q["@type"] == "ZTE.MarginalMarkQueue"
    assert q["sheet_count"] == 1
    assert q["sheets"][0]["printed_code"] == "U-m"
    assert q["sheets"][0]["ovals"][0]["option_id"] == "dan"


def test_marginal_mark_queue_http_and_meter() -> None:
    obs = MemoryObservabilityDriver()
    app = _create_app()(observability=obs)
    app.state.reviews["U-m"] = {
        "printed_code": "U-m",
        "mark_fill_threshold": 0.10,
        "fills": {"dan": 0.09},
        "status": "open",
    }
    client = TestClient(app)
    r = client.get("/queries/MarginalMarkQueue")
    assert r.status_code == 200
    assert "no-store" in r.headers.get("cache-control", "").lower()
    body = r.json()["body"]
    assert body["sheet_count"] == 1
    names = [c["name"] for c in obs.counts]
    assert "query.MarginalMarkQueue" in names
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]
