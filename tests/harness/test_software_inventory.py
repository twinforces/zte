"""VVSG 3.2-D installed software. Empty binary is Don't Know."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from software_bom import software_inventory
from system_id import occupancy_counters


def test_occupancy_binaries_can_be_dont_know() -> None:
    body = software_inventory(
        counters=[
            {
                "name": "zte-counter-go",
                "language": "Go",
                "source_sha256": "ab" * 32,
                "binary_sha256": None,
            }
        ]
    )
    assert body["@type"] == "ZTE.SoftwareInventory"
    assert body["standard"] == "VVSG 2.0 3.2-D"
    assert body["dont_know_binaries"] == ["zte-counter-go"]
    assert body["items"][0]["dont_know_binary"] is True


def test_software_inventory_is_public() -> None:
    client = TestClient(create_app(":memory:"))
    r = client.get("/queries/SoftwareInventory")
    assert r.status_code == 200
    assert "no-store" in r.headers.get("cache-control", "").lower()
    body = r.json()["body"]
    names = [i["name"] for i in body["items"]]
    assert names[:3] == [c["name"] for c in occupancy_counters()]
    assert "python" in names
    assert body["item_count"] == len(body["items"])


def test_mark_threshold_report_is_public() -> None:
    client = TestClient(create_app(":memory:"))
    r = client.get("/queries/MarkThresholdReport")
    assert r.status_code == 200
    body = r.json()["body"]
    assert body["@type"] == "ZTE.MarkThresholdReport"
    assert body["standard"] == "VVSG 2.0 1.1.6-G"
    assert body["mark_fill_threshold"] == 0.1
    assert body["mark_fill_tie_epsilon"] == 0.05
