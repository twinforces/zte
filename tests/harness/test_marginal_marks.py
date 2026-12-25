"""Mark station: overvote, undervote, unreadable, non-vote. Two-party occupancy."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from ballot_review import classify_contests, is_marginal, marginal_mark_queue, station_classes
from hand_marks import kitchen_book, light_tick_on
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
    assert "unreadable" in q["sheets"][0]["classes"]
    assert q["class_counts"]["unreadable"] == 1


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


def _opts():
    return [
        {"option_id": "dan", "contest_id": "mayor"},
        {"option_id": "ada", "contest_id": "mayor"},
    ]


def test_station_classes_overvote_undervote_nonvote() -> None:
    over = classify_contests(
        {"dan": 0.9, "ada": 0.9},
        _opts(),
        {"mayor": 1},
        0.10,
    )
    assert over[0]["class"] == "overvote"
    assert station_classes(over) == ["overvote"]
    under = classify_contests(
        {"dan": 0.04, "ada": 0.0},
        _opts(),
        {"mayor": 1},
        0.10,
    )
    assert under[0]["class"] == "undervote"
    assert "undervote" in station_classes(under)
    lost = classify_contests(
        {"dan": 0.9, "ada": 0.2},
        _opts(),
        {"mayor": 1},
        0.10,
    )
    assert lost[0]["class"] == "ok"
    assert "non-vote" in station_classes(lost)
    oval = {o["option_id"]: o["class"] for o in lost[0]["ovals"]}
    assert oval["dan"] == "vote"
    assert oval["ada"] == "non-vote"
    packed = classify_contests(
        {"dan": 0.9, "ada": 0.0},
        _opts(),
        {"mayor": 1},
        0.10,
    )
    assert packed[0]["class"] == "ok"
    assert station_classes(packed) == []
    ranked = classify_contests(
        {"dan": 0.9, "ada": 0.0},
        _opts(),
        {"mayor": 1},
        0.10,
        vote_variation={"mayor": "rcv"},
    )
    assert ranked[0]["class"] == "unreadable"
    assert "unreadable" in station_classes(ranked)


def test_blank_contest_stays_off_the_station() -> None:
    q = marginal_mark_queue(
        {
            "U-blank": {
                "printed_code": "U-blank",
                "mark_fill_threshold": 0.10,
                "vote_for": {"mayor": 1},
                "options": _opts(),
                "fills": {"dan": 0.0, "ada": 0.0},
                "status": "open",
            }
        }
    )
    assert q["sheet_count"] == 0


def test_light_tick_http_is_unreadable() -> None:
    book = kitchen_book()
    png = light_tick_on(book, "ada")
    app = _create_app()()
    client = TestClient(app)
    sha = client.put("/objects", content=png).json()["png_sha256"]
    r = client.post(
        "/commands/CommitImagePair",
        json={
            "meta": {"actor_key_id": "gov"},
            "body": {
                "pair_id": book["printed_code"],
                "png_sha256_a": sha,
                "png_sha256_b": sha,
                "book": book,
                "vote_for": {"mayor": 1},
            },
        },
    )
    assert r.status_code == 200, r.text
    q = client.get("/queries/MarginalMarkQueue").json()["body"]
    assert q["sheet_count"] == 1
    assert "unreadable" in q["sheets"][0]["classes"]
    gal = client.get("/queries/CloseContestGallery", params={"id": "mayor"}).json()["body"]
    assert gal["@type"] == "ZTE.CloseContestGallery"
    assert gal["oval_count"] >= 2
    lat = client.get("/queries/LogicAndAccuracy").json()["body"]
    assert lat["@type"] == "ZTE.LogicAndAccuracyReport"
    assert lat["sheet_count"] == 1
    assert len(lat["report_sha256"]) == 64
