"""RLA sample: public seed, alpha as a knob, biased list DETECTED."""

from __future__ import annotations

import importlib.util
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from board import MemoryBulletinBoard
from occupancy import (
    HttpOccupancyDriver,
    MemoryOccupancy,
    ObservedOccupancyDriver,
    from_env as occupancy_from_env,
)
from observability import MemoryObservabilityDriver
from notify import MemoryNotificationDriver
from rla import comparison_n, permute_ids
from virtual_shuffle import permute_committed
from uuidv7 import uuid_version

_APP = Path(__file__).resolve().parents[2] / "services" / "audit" / "app.py"
_COUNT = Path(__file__).resolve().parents[2] / "services" / "counting" / "app.py"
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


def _create_counting_app():
    spec = importlib.util.spec_from_file_location("zte_counting_app_rla", _COUNT)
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


def test_expand_rla_sample_command_meter_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-3",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-exp",
            "ids": IDS,
        },
    ).json()["body"]
    sid = rec["id"]
    exp = _cmd(
        client,
        "ExpandRLASample",
        {"id": sid, "ids": IDS, "extra": 10},
    )
    assert exp.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "command.ExpandRLASample" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sid not in blob
    assert "set-exp" not in blob
    assert "U-1" not in blob


def test_draw_rla_sample_command_meter_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-1",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-rla",
            "ids": IDS,
        },
    ).json()["body"]
    names = [c["name"] for c in obs.counts]
    assert "command.DrawRLASample" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-rla" not in blob
    assert rec["id"] not in blob
    assert "U-1" not in blob
    assert "beacon-1" not in blob


def test_rla_sample_query_meter_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    body = {
        "seed": "beacon-1",
        "alpha": ALPHA,
        "diluted_margin": MARGIN,
        "image_set_id": "set-rla",
        "ids": IDS,
    }
    first = _cmd(client, "DrawRLASample", body)
    rec = first.json()["body"]
    r = client.get("/queries/RLASample", params={"id": "set-rla"})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.RLASample" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-rla" not in blob
    assert rec["id"] not in blob
    assert "U-1" not in blob
    assert "beacon-1" not in blob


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


def test_rla_sample_bias_query_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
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
    q = client.get("/queries/RLASampleBias", params={"id": "set-bias"})
    assert q.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.RLASampleBias" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-bias" not in blob
    assert "beacon-2" not in blob
    assert "U-1" not in blob


def test_claimed_order_mismatch_is_detected() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(bulletin=bb))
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
    listed = bb.latest("ZTE.RLASampleBias")
    assert listed is not None
    assert listed["seed"] == "beacon-2"
    q = client.get("/queries/RLASampleBias", params={"id": "set-bias"})
    assert q.status_code == 200
    assert q.json()["body"]["seed"] == "beacon-2"
    missing = client.get("/queries/RLASampleBias", params={"id": "set-none"})
    assert missing.status_code == 404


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


def _paper(u: str, marked: str) -> list[dict]:
    return [
        {"actor_id": "a", "wire": _wire(u, marked)},
        {"actor_id": "b", "wire": _wire(u, marked)},
    ]


def test_record_rla_comparison_command_meter_omits_ids() -> None:
    occ = MemoryOccupancy()
    occ.put_agreed("set-cmp", [_wire(u, "dan") for u in IDS])
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(occupancy=occ, observability=obs))
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-4",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-cmp",
            "ids": IDS,
        },
    ).json()["body"]
    sid = rec["id"]
    u = rec["order"][0]
    r = _cmd(
        client,
        "RecordRLAComparison",
        {"sample_id": sid, "ballot_id": u, "paper_marks": _paper(u, "dan")},
    )
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "command.RecordRLAComparison" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sid not in blob
    assert u not in blob
    assert "set-cmp" not in blob


def test_rla_discrepancy_query_meter_omits_ids() -> None:
    occ = MemoryOccupancy()
    occ.put_agreed("set-cmp", [_wire(u, "dan") for u in IDS])
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(occupancy=occ, observability=obs))
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-4",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-cmp",
            "ids": IDS,
        },
    ).json()["body"]
    sid = rec["id"]
    u2 = rec["order"][1]
    _cmd(
        client,
        "RecordRLAComparison",
        {"sample_id": sid, "ballot_id": u2, "paper_marks": _paper(u2, "ada")},
    )
    q = client.get("/queries/RLADiscrepancy", params={"id": f"{sid}:{u2}"})
    assert q.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.RLADiscrepancy" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sid not in blob
    assert u2 not in blob
    assert "set-cmp" not in blob


def test_rla_paper_disagreement_query_meter_omits_ids() -> None:
    occ = MemoryOccupancy()
    occ.put_agreed("set-cmp", [_wire(u, "dan") for u in IDS])
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(occupancy=occ, observability=obs))
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-4",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-cmp",
            "ids": IDS,
        },
    ).json()["body"]
    sid = rec["id"]
    u3 = rec["order"][2]
    _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": u3,
            "paper_marks": [
                {"actor_id": "a", "wire": _wire(u3, "dan")},
                {"actor_id": "b", "wire": _wire(u3, "ada")},
            ],
        },
    )
    q = client.get("/queries/RLAPaperDisagreement", params={"id": f"{sid}:{u3}"})
    assert q.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.RLAPaperDisagreement" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sid not in blob
    assert u3 not in blob
    assert "set-cmp" not in blob


def test_rla_paper_disagreement_official_alert_omits_ids() -> None:
    occ = MemoryOccupancy()
    occ.put_agreed("set-cmp", [_wire(u, "dan") for u in IDS])
    obs = MemoryObservabilityDriver()
    inner = MemoryNotificationDriver()
    client = TestClient(
        _create_app()(occupancy=occ, observability=obs, notification_driver=inner)
    )
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-4",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-cmp",
            "ids": IDS,
        },
    ).json()["body"]
    sid = rec["id"]
    u3 = rec["order"][2]
    split = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": u3,
            "paper_marks": [
                {"actor_id": "a", "wire": _wire(u3, "dan")},
                {"actor_id": "b", "wire": _wire(u3, "ada")},
            ],
        },
    )
    assert split.status_code == 409
    assert inner.sent[-1]["payload"]["kind"] == "disagreement"
    assert sid not in str(inner.sent[-1]["payload"])
    assert u3 not in str(inner.sent[-1]["payload"])
    names = [c["name"] for c in obs.counts]
    assert "send.NotificationDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sid not in blob
    assert u3 not in blob
    assert "set-cmp" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
    h = TestClient(_create_app()()).get("/health").json()
    assert h["notification"] == "NullNotificationDriver"


def test_paper_matches_cvr_and_mismatch_is_detected() -> None:
    occ = MemoryOccupancy()
    occ.put_agreed("set-cmp", [_wire(u, "dan") for u in IDS])
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(occupancy=occ, bulletin=bb))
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
        {"sample_id": sid, "ballot_id": u, "paper_marks": _paper(u, "dan")},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["body"]["status"] == "match"
    retry = _cmd(
        client,
        "RecordRLAComparison",
        {"sample_id": sid, "ballot_id": u, "paper_marks": _paper(u, "dan")},
    )
    assert retry.status_code == 200
    u2 = rec["order"][1]
    bad = _cmd(
        client,
        "RecordRLAComparison",
        {"sample_id": sid, "ballot_id": u2, "paper_marks": _paper(u2, "ada")},
    )
    assert bad.status_code == 409
    assert bad.json()["code"] == "rla_discrepancy"
    assert bad.json()["body"]["@type"] == "ZTE.RLADiscrepancy"
    disc = bb.latest("ZTE.RLADiscrepancy")
    assert disc is not None
    assert disc["ballot_id"] == u2
    q = client.get("/queries/RLADiscrepancy", params={"id": f"{sid}:{u2}"})
    assert q.status_code == 200
    assert q.json()["body"]["ballot_id"] == u2
    listed = client.get("/queries/RLASample", params={"id": sid}).json()["body"]
    assert listed["n"] == n0
    assert listed["mismatch_count"] == 1
    assert listed["mismatched_ballot_ids"] == [u2]
    u3 = rec["order"][2]
    split = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": u3,
            "paper_marks": [
                {"actor_id": "a", "wire": _wire(u3, "dan")},
                {"actor_id": "b", "wire": _wire(u3, "ada")},
            ],
        },
    )
    assert split.status_code == 409
    assert split.json()["body"]["@type"] == "ZTE.RLAPaperDisagreement"
    paper = bb.latest("ZTE.RLAPaperDisagreement")
    assert paper is not None
    assert paper["ballot_id"] == u3
    pq = client.get("/queries/RLAPaperDisagreement", params={"id": f"{sid}:{u3}"})
    assert pq.status_code == 200
    assert pq.json()["body"]["ballot_id"] == u3
    outside = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": "U-not-drawn",
            "paper_marks": _paper("U-not-drawn", "dan"),
        },
    )
    assert outside.status_code == 400
    assert outside.json()["code"] == "not_in_sample"
    race = _cmd(client, "TriggerMulligan", {"reason": "rla mismatch"})
    assert race.status_code == 404


def test_audit_occupancy_meter_omits_ids() -> None:
    occ = MemoryOccupancy()
    occ.put_agreed("set-meter", [_wire("U-1", "dan")])
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(occupancy=occ, observability=obs))
    r = client.get("/queries/OccupancyWires", params={"id": "set-meter"})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "agreed_wires.OccupancyDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-meter" not in blob
    assert "U-1" not in blob


def test_clerk_cvr_wire_is_forbidden() -> None:
    occ = MemoryOccupancy()
    occ.put_agreed("set-clerk", [_wire(u, "dan") for u in IDS])
    client = TestClient(_create_app()(occupancy=occ))
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-5",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-clerk",
            "ids": IDS,
        },
    ).json()["body"]
    u = rec["order"][0]
    r = _cmd(
        client,
        "RecordRLAComparison",
        {
            "sample_id": rec["id"],
            "ballot_id": u,
            "cvr_wire": _wire(u, "ada"),
            "paper_marks": _paper(u, "ada"),
        },
    )
    assert r.status_code == 400
    assert r.json()["code"] == "clerk_cvr_forbidden"


def test_rla_needs_agreed_occupancy() -> None:
    client = TestClient(_create_app()())
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-6",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-none",
            "ids": IDS,
        },
    ).json()["body"]
    u = rec["order"][0]
    missing = _cmd(
        client,
        "RecordRLAComparison",
        {"sample_id": rec["id"], "ballot_id": u, "paper_marks": _paper(u, "dan")},
    )
    assert missing.status_code == 409
    assert missing.json()["code"] == "no_agreed_occupancy"
    occ = MemoryOccupancy()
    occ.put_disagreed("set-split")
    split_client = TestClient(_create_app()(occupancy=occ))
    split_rec = _cmd(
        split_client,
        "DrawRLASample",
        {
            "seed": "beacon-7",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-split",
            "ids": IDS,
        },
    ).json()["body"]
    disagreed = _cmd(
        split_client,
        "RecordRLAComparison",
        {
            "sample_id": split_rec["id"],
            "ballot_id": split_rec["order"][0],
            "paper_marks": _paper(split_rec["order"][0], "dan"),
        },
    )
    assert disagreed.status_code == 409
    assert disagreed.json()["code"] == "counter_disagreement"


def test_rla_reads_counting_counter_agreement() -> None:
    occ = MemoryOccupancy()
    counting = TestClient(_create_counting_app()(occupancy=occ))
    audit = TestClient(_create_app()(occupancy=occ))
    wires = [_wire(u, "dan") for u in IDS]
    for counter_id in ("cpp", "go", "rust"):
        r = _cmd(
            counting,
            "RecordCounterReport",
            {"counter_id": counter_id, "image_set_id": "set-share", "wires": wires},
        )
        assert r.status_code == 200, r.text
    listed = counting.get("/queries/OccupancyWires", params={"id": "set-share"})
    assert listed.status_code == 200
    via_audit = audit.get("/queries/OccupancyWires", params={"id": "set-share"})
    assert via_audit.status_code == 200
    assert via_audit.json()["body"]["wires_sha256"] == listed.json()["body"]["wires_sha256"]
    rec = _cmd(
        audit,
        "DrawRLASample",
        {
            "seed": "beacon-8",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-share",
            "ids": IDS,
        },
    ).json()["body"]
    u = rec["order"][0]
    ok = _cmd(
        audit,
        "RecordRLAComparison",
        {"sample_id": rec["id"], "ballot_id": u, "paper_marks": _paper(u, "dan")},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["body"]["status"] == "match"


def test_agreed_occupancy_missing_sheet_is_unknown() -> None:
    occ = MemoryOccupancy()
    occ.put_agreed("set-miss", [_wire("U-only", "dan")])
    client = TestClient(_create_app()(occupancy=occ))
    rec = _cmd(
        client,
        "DrawRLASample",
        {
            "seed": "beacon-9",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-miss",
            "ids": IDS,
        },
    ).json()["body"]
    u = rec["order"][0]
    r = _cmd(
        client,
        "RecordRLAComparison",
        {"sample_id": rec["id"], "ballot_id": u, "paper_marks": _paper(u, "dan")},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "unknown_occupancy_sheet"


def test_http_occupancy_driver_reads_counting_not_shared_memory() -> None:
    counting = TestClient(_create_counting_app()())
    drv = HttpOccupancyDriver(lambda path, params: counting.get(path, params=params))
    assert drv.agreement_status("set-http") is None
    wires = [_wire(u, "dan") for u in IDS]
    for counter_id in ("cpp", "go", "rust"):
        r = _cmd(
            counting,
            "RecordCounterReport",
            {"counter_id": counter_id, "image_set_id": "set-http", "wires": wires},
        )
        assert r.status_code == 200, r.text
    assert drv.agreement_status("set-http") == "agreed"
    assert drv.agreed_wire("set-http", "U-1")["ballot_id"] == "U-1"
    audit = TestClient(_create_app()(occupancy=drv))
    rec = _cmd(
        audit,
        "DrawRLASample",
        {
            "seed": "beacon-10",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-http",
            "ids": IDS,
        },
    ).json()["body"]
    u = rec["order"][0]
    ok = _cmd(
        audit,
        "RecordRLAComparison",
        {"sample_id": rec["id"], "ballot_id": u, "paper_marks": _paper(u, "dan")},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["body"]["status"] == "match"


def test_http_occupancy_driver_maps_disagreement() -> None:
    counting = TestClient(_create_counting_app()())
    drv = HttpOccupancyDriver(lambda path, params: counting.get(path, params=params))
    wires = [_wire(u, "dan") for u in IDS[:2]]
    flipped = [_wire(u, "ada") for u in IDS[:2]]
    assert _cmd(
        counting,
        "RecordCounterReport",
        {"counter_id": "cpp", "image_set_id": "set-http-bad", "wires": wires},
    ).status_code == 200
    assert _cmd(
        counting,
        "RecordCounterReport",
        {"counter_id": "go", "image_set_id": "set-http-bad", "wires": wires},
    ).status_code == 200
    third = _cmd(
        counting,
        "RecordCounterReport",
        {"counter_id": "rust", "image_set_id": "set-http-bad", "wires": flipped},
    )
    assert third.status_code == 409
    assert drv.agreement_status("set-http-bad") == "disagreed"
    assert drv.agreed_wires("set-http-bad") is None


def test_http_occupancy_driver_detects_rewritten_wires() -> None:
    counting = TestClient(_create_counting_app()())
    wires = [_wire(u, "dan") for u in IDS]
    for counter_id in ("cpp", "go", "rust"):
        assert (
            _cmd(
                counting,
                "RecordCounterReport",
                {"counter_id": counter_id, "image_set_id": "set-tamper", "wires": wires},
            ).status_code
            == 200
        )
    honest = counting.get("/queries/OccupancyWires", params={"id": "set-tamper"}).json()
    forged = deepcopy(honest)
    forged["body"]["wires"][0]["marks"][0]["state"] = "mark"

    class _Resp:
        def __init__(self, payload: dict):
            self.status_code = 200
            self._payload = payload

        def json(self) -> dict:
            return self._payload

    drv = HttpOccupancyDriver(lambda path, params: _Resp(forged))
    assert drv.agreement_status("set-tamper") == "tampered"
    assert drv.agreed_wires("set-tamper") is None
    bb = MemoryBulletinBoard()
    audit = TestClient(_create_app()(occupancy=drv, bulletin=bb))
    rec = _cmd(
        audit,
        "DrawRLASample",
        {
            "seed": "beacon-11",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-tamper",
            "ids": IDS,
        },
    ).json()["body"]
    r = _cmd(
        audit,
        "RecordRLAComparison",
        {
            "sample_id": rec["id"],
            "ballot_id": rec["order"][0],
            "paper_marks": _paper(rec["order"][0], "dan"),
        },
    )
    assert r.status_code == 409
    assert r.json()["code"] == "occupancy_tamper"
    listed = bb.latest("ZTE.OccupancyTamper")
    assert listed is not None
    assert listed["image_set_id"] == "set-tamper"
    q = audit.get("/queries/OccupancyTamper", params={"id": "set-tamper"})
    assert q.status_code == 200
    assert q.json()["body"]["image_set_id"] == "set-tamper"
    retry = audit.get("/queries/OccupancyWires", params={"id": "set-tamper"})
    assert retry.status_code == 409
    assert retry.json()["body"]["detected_at"] == q.json()["body"]["detected_at"]


def test_audit_occupancy_tamper_query_error_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    missing = client.get("/queries/OccupancyTamper", params={"id": "set-tamper"})
    assert missing.status_code == 404
    names = [c["name"] for c in obs.counts]
    assert "query.OccupancyTamper" in names
    assert "query.OccupancyTamper.error" in names
    err = next(c for c in obs.counts if c["name"] == "query.OccupancyTamper.error")
    assert err["tags"]["status"] == "404"
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-tamper" not in blob


def test_occupancy_from_env_stays_memory_without_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ZTE_COUNTING_URL", raising=False)
    occ = occupancy_from_env()
    assert type(occ).__name__ == "MemoryOccupancy"


def test_occupancy_from_env_wraps_when_obs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ZTE_COUNTING_URL", raising=False)
    obs = MemoryObservabilityDriver()
    occ = occupancy_from_env(obs)
    assert isinstance(occ, ObservedOccupancyDriver)
    occ.put_agreed("set-env", [{"ballot_id": "U-env", "marks": []}])
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "put_agreed.OccupancyDriver" in [c["name"] for c in obs.counts]
    assert "U-env" not in blob
    assert "set-env" not in blob
