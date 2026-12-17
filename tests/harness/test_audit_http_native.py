"""Go/Rust audit CQRS HTTP. Python is tests only."""

from __future__ import annotations

import httpx
import pytest

from native_cqrs import ROOT, need_bin, spawn
from rla import permute_ids

IDS = [f"U-{i}" for i in range(1, 81)]
ALPHA = 0.05
MARGIN = 0.10

BINS = {
    "go": (
        ROOT / "services" / "audit" / "http-go" / "build" / "zte-audit-go",
        ROOT / "services" / "audit" / "http-go" / "build.sh",
        "go",
    ),
    "rust": (
        ROOT / "services" / "audit" / "http-rust" / "target" / "release" / "zte-audit-rust",
        ROOT / "services" / "audit" / "http-rust" / "build.sh",
        "cargo",
    ),
}


@pytest.fixture(params=["go", "rust"])
def audit(request):
    path, build, tool = BINS[request.param]
    yield from spawn(need_bin(path, build, tool))


def _cmd(base: str, name: str, body: dict) -> httpx.Response:
    return httpx.post(f"{base}/commands/{name}", json={"body": body}, timeout=5)


def test_health_xml_hard_delete(audit: str) -> None:
    h = httpx.get(f"{audit}/health", timeout=5).json()
    assert h["ok"] is True
    assert h["service"] == "audit"
    assert h["runtime"] in ("go", "rust")
    bad = _cmd(audit, "HardDeleteVoter", {"id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = httpx.post(
        f"{audit}/commands/DrawRLASample",
        content=b"<rla/>",
        headers={"Content-Type": "application/xml"},
        timeout=5,
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"


def test_draw_sample_matches_python_permutation(audit: str) -> None:
    r = _cmd(
        audit,
        "DrawRLASample",
        {
            "seed": "beacon-1",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-1",
            "ids": IDS,
        },
    )
    assert r.status_code == 200, r.text
    rec = r.json()["body"]
    expect = permute_ids(IDS, "beacon-1")
    assert rec["order"] == expect[: rec["n"]]
    assert rec["n"] == 29
    listed = httpx.get(f"{audit}/queries/RLASample", params={"id": "set-1"}, timeout=5)
    assert listed.status_code == 200
    assert listed.json()["body"]["order"] == rec["order"]


def test_biased_claimed_order_detected(audit: str) -> None:
    r = _cmd(
        audit,
        "DrawRLASample",
        {
            "seed": "beacon-2",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-bias",
            "ids": IDS,
            "order": list(reversed(IDS[:29])),
        },
    )
    assert r.status_code == 409
    assert r.json()["code"] == "biased_sample"
    bias = httpx.get(f"{audit}/queries/RLASampleBias", params={"id": "set-bias"}, timeout=5)
    assert bias.status_code == 200


def test_observer_index_has_no_narrative(audit: str) -> None:
    r = _cmd(
        audit,
        "SubmitObserverReport",
        {"precinct_id": "p1", "party_id": "A", "text": "captain saw a stack"},
    )
    assert r.status_code == 200
    idx = httpx.get(f"{audit}/queries/ObserverReportIndex", timeout=5).json()["body"]
    assert idx["report_count"] == 1
    assert "captain" not in str(idx)
    assert idx["rows"][0]["count"] == 1


def test_clerk_cvr_forbidden(audit: str) -> None:
    drawn = _cmd(
        audit,
        "DrawRLASample",
        {
            "seed": "beacon-cvr",
            "alpha": ALPHA,
            "diluted_margin": MARGIN,
            "image_set_id": "set-cvr",
            "ids": IDS,
        },
    )
    sid = drawn.json()["body"]["id"]
    r = _cmd(
        audit,
        "RecordRLAComparison",
        {
            "sample_id": sid,
            "ballot_id": drawn.json()["body"]["order"][0],
            "paper_marks": [{}, {}],
            "cvr_wire": {"ballot_id": "x"},
        },
    )
    assert r.status_code == 400
    assert r.json()["code"] == "clerk_cvr_forbidden"
