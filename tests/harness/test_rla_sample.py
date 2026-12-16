"""RLA sample: public seed, alpha as a knob, biased list DETECTED."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from board import MemoryBulletinBoard
from rla import comparison_n, permute_ids
from virtual_shuffle import permute_committed
from uuidv7 import uuid_version

_APP = Path(__file__).resolve().parents[2] / "services" / "audit" / "app.py"
_RLA = Path(__file__).resolve().parents[2] / "services" / "audit" / "rla.py"

IDS = [f"U-{i}" for i in range(1, 81)]
# Test example only. Not a production value.
ALPHA = 0.05
MARGIN = 0.10


def _create_app():
    spec = importlib.util.spec_from_file_location("zte_audit_app_rla", _APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict):
    return client.post(f"/commands/{name}", json={"body": body})


def test_comparison_n_is_not_a_compiled_constant() -> None:
    n = comparison_n(alpha=ALPHA, diluted_margin=MARGIN, universe=len(IDS))
    assert n == 29
    assert n < len(IDS)
    with pytest.raises(ValueError, match="alpha_knob"):
        comparison_n(alpha=0, diluted_margin=MARGIN, universe=10)
    src = _RLA.read_text(encoding="utf-8")
    assert "0.05" not in src


def test_rla_seed_does_not_match_count_shuffle() -> None:
    assert permute_ids(IDS, "seed-1") != permute_committed(IDS, "seed-1")


def test_draw_sample_is_public_and_deterministic() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(bulletin=bb))
    body = {
        "seed": "beacon-1",
        "alpha": ALPHA,
        "diluted_margin": MARGIN,
        "image_set_id": "set-rla",
        "ids": IDS,
    }
    first = _cmd(client, "DrawRLASample", body)
    assert first.status_code == 200, first.text
    rec = first.json()["body"]
    assert rec["@type"] == "ZTE.RLASample"
    assert uuid_version(rec["id"]) == 7
    assert rec["n"] == 29
    assert rec["alpha"] == ALPHA
    assert rec["order"] != IDS[:29]
    assert sorted(rec["order"]) != sorted(IDS)
    assert len(rec["order"]) == 29
    retry = _cmd(client, "DrawRLASample", body)
    assert retry.status_code == 200
    assert retry.json()["body"]["order_sha256"] == rec["order_sha256"]
    listed = bb.latest("ZTE.RLASample")
    assert listed is not None
    assert listed["seed"] == "beacon-1"
    q = client.get("/queries/RLASample", params={"id": "set-rla"})
    assert q.status_code == 200
    assert q.json()["body"]["id"] == rec["id"]


def test_claimed_order_mismatch_is_detected() -> None:
    client = TestClient(_create_app()())
    cherry = list(reversed(IDS))[:29]
    r = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-2",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-bias",
            "ids": IDS,
            "order": cherry,
        },
    )
    assert r.status_code == 409
    assert r.json()["code"] == "biased_sample"
    assert r.json()["body"]["@type"] == "ZTE.RLASampleBias"


def test_under_sample_and_expand() -> None:
    client = TestClient(_create_app()())
    small = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-3",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-exp",
            "ids": IDS,
            "n": 5,
        },
    )
    assert small.status_code == 400
    assert small.json()["code"] == "under_sample"
    drawn = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-3",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-exp",
            "ids": IDS,
        },
    )
    sid = drawn.json()["body"]["id"]
    n0 = drawn.json()["body"]["n"]
    exp = _cmd(
        client,
        "ExpandRLASample",
        {"id": sid, "ids": IDS, "extra": 10},
    )
    assert exp.status_code == 200, exp.text
    assert exp.json()["body"]["n"] == n0 + 10
    assert exp.json()["body"]["expanded"] is True
    assert set(drawn.json()["body"]["order"]).issubset(set(exp.json()["body"]["order"]))


def _wire(u: str, marked: str) -> dict:
    return {
        "ballot_id": u,
        "marks": [
            {"option_id": "ada", "state": "mark" if marked == "ada" else "no_mark"},
            {"option_id": "dan", "state": "mark" if marked == "dan" else "no_mark"},
        ],
    }


def test_paper_matches_cvr_and_mismatch_is_detected() -> None:
    client = TestClient(_create_app()())
    drawn = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-4",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-cmp",
            "ids": IDS,
        },
    )
    rec = drawn.json()["body"]
    sid = rec["id"]
    u = rec["order"][0]
    n0 = rec["n"]
    ok = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": u,
            "cvr_wire": _wire(u, "dan"),
            "paper_marks": [
                {"actor_id": "a", "wire": _wire(u, "dan")},
                {"actor_id": "b", "wire": _wire(u, "dan")},
            ],
        },
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["body"]["status"] == "match"
    retry = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": u,
            "cvr_wire": _wire(u, "dan"),
            "paper_marks": [
                {"actor_id": "a", "wire": _wire(u, "dan")},
                {"actor_id": "b", "wire": _wire(u, "dan")},
            ],
        },
    )
    assert retry.status_code == 200
    u2 = rec["order"][1]
    bad = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": u2,
            "cvr_wire": _wire(u2, "dan"),
            "paper_marks": [
                {"actor_id": "a", "wire": _wire(u2, "ada")},
                {"actor_id": "b", "wire": _wire(u2, "ada")},
            ],
        },
    )
    assert bad.status_code == 409
    assert bad.json()["code"] == "rla_discrepancy"
    assert bad.json()["body"]["@type"] == "ZTE.RLADiscrepancy"
    listed = client.get("/queries/RLASample", params={"id": sid}).json()["body"]
    assert listed["n"] == n0
    assert listed["mismatch_count"] == 1
    assert listed["mismatched_ballot_ids"] == [u2]
    split = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": rec["order"][2],
            "cvr_wire": _wire(rec["order"][2], "dan"),
            "paper_marks": [
                {"actor_id": "a", "wire": _wire(rec["order"][2], "dan")},
                {"actor_id": "b", "wire": _wire(rec["order"][2], "ada")},
            ],
        },
    )
    assert split.status_code == 409
    assert split.json()["body"]["@type"] == "ZTE.RLAPaperDisagreement"
    outside = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": "U-not-drawn",
            "cvr_wire": _wire("U-not-drawn", "dan"),
            "paper_marks": [
                {"actor_id": "a", "wire": _wire("U-not-drawn", "dan")},
                {"actor_id": "b", "wire": _wire("U-not-drawn", "dan")},
            ],
        },
    )
    assert outside.status_code == 400
    assert outside.json()["code"] == "not_in_sample"
    race = _cmd(client, "TriggerMulligan", {"reason": "rla mismatch"})
    assert race.status_code == 404
