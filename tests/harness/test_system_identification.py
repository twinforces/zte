"""Public SystemIdentification: which product, ledger, and counters."""

from __future__ import annotations

import hashlib

from fastapi.testclient import TestClient

from app import create_app
from system_id import COUNTERS, ROOT, occupancy_counters, sha256_file


def test_system_identification_is_public_and_uncached() -> None:
    client = TestClient(create_app(":memory:"))
    r = client.get("/queries/SystemIdentification")
    assert r.status_code == 200
    assert "no-store" in r.headers.get("cache-control", "").lower()
    body = r.json()["body"]
    assert body["@type"] == "ZTE.SystemIdentification"
    assert body["product"] == "ZTE"
    assert body["product_name"] == "Zero-Trust Election"
    assert body["service"] == "registration"
    assert body["runtime"] == "python"
    assert body["ledger"] == "duckdb"
    assert body["fabric_version"] is None
    assert [c["name"] for c in body["counters"]] == [
        "zte-counter-cpp",
        "zte-counter-go",
        "zte-counter-rust",
    ]
    expected = occupancy_counters()
    for got, want in zip(body["counters"], expected, strict=True):
        assert got["language"] == want["language"]
        assert got["source_sha256"] == want["source_sha256"]
        assert got["binary_sha256"] == want["binary_sha256"]
        assert got["source_sha256"] and len(got["source_sha256"]) == 64
    assert body["style_hashes"] == []


def test_counter_hashes_match_files_on_disk() -> None:
    rows = occupancy_counters()
    for spec, row in zip(COUNTERS, rows, strict=True):
        src = ROOT / spec["source"]
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        assert row["source_sha256"] == digest
        assert sha256_file(src) == digest
        binary = ROOT / spec["binary"]
        if binary.is_file():
            assert row["binary_sha256"] == hashlib.sha256(binary.read_bytes()).hexdigest()
        else:
            assert row["binary_sha256"] is None


def test_system_identification_does_not_need_piv() -> None:
    client = TestClient(create_app(":memory:"))
    r = client.get("/queries/SystemIdentification")
    assert r.status_code == 200
    with_actor = client.get(
        "/queries/SystemIdentification",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert with_actor.status_code == 200
    assert with_actor.json()["body"]["product"] == "ZTE"


def test_system_identification_names_fabric_when_pointed_at_gateway() -> None:
    client = TestClient(create_app(":memory:", fabric_gateway="http://127.0.0.1:7474"))
    body = client.get("/queries/SystemIdentification").json()["body"]
    assert body["ledger"] == "fabric"
    assert body["fabric_version"] == "2.5.16"


def test_system_identification_lists_published_style_hashes() -> None:
    app = create_app(":memory:")
    app.state.ledger.con.execute(
        """
        INSERT INTO published_ballot_defs
          (id, precinct_id, ballot_style_id, book_json, yaml_text, yaml_sha256, page_count, published_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            "def-1",
            "p1",
            "p1",
            "{}",
            "x: 1",
            "ab" * 32,
            1,
            "2026-12-24T00:00:00Z",
        ],
    )
    client = TestClient(app)
    hashes = client.get("/queries/SystemIdentification").json()["body"]["style_hashes"]
    assert hashes == [
        {
            "id": "def-1",
            "precinct_id": "p1",
            "ballot_style_id": "p1",
            "yaml_sha256": "ab" * 32,
            "published_at": "2026-12-24T00:00:00Z",
        }
    ]
