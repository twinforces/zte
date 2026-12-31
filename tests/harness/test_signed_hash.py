"""Public SignedHashValidation: TA3.2-E hex in glass. Empty binary is Don't Know."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from signed_hash import canonical_report_sha256, digest_input, signed_hash_validation
from system_id import occupancy_counters


def test_empty_binary_is_dont_know_not_a_failed_gather() -> None:
    counters = [
        {
            "name": "zte-counter-go",
            "language": "Go",
            "source_sha256": "ab" * 32,
            "binary_sha256": None,
        }
    ]
    body = signed_hash_validation(counters=counters, style_hashes=[])
    assert body["@type"] == "ZTE.SignedHashValidation"
    assert body["standard"] == "VVSG 2.0 TA3.2-E"
    assert body["dont_know_binaries"] == ["zte-counter-go"]
    assert body["components"][0]["binary_sha256"] is None
    assert len(body["report_sha256"]) == 64
    assert body["report_sha256"] == canonical_report_sha256(digest_input(counters, []))


def test_signed_hash_is_public_and_dont_know_empty_binary() -> None:
    client = TestClient(create_app(":memory:"))
    r = client.get("/queries/SignedHashValidation")
    assert r.status_code == 200
    assert "no-store" in r.headers.get("cache-control", "").lower()
    body = r.json()["body"]
    assert body["@type"] == "ZTE.SignedHashValidation"
    assert body["product"] == "ZTE"
    assert len(body["report_sha256"]) == 64
    expected = occupancy_counters()
    assert [c["name"] for c in body["components"]] == [c["name"] for c in expected]
    missing = [c["name"] for c in expected if not c.get("binary_sha256")]
    assert body["dont_know_binaries"] == missing
    with_actor = client.get(
        "/queries/SignedHashValidation",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert with_actor.status_code == 200
    assert with_actor.json()["body"]["report_sha256"] == body["report_sha256"]


def test_published_style_hashes_enter_the_digest() -> None:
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
            "2026-12-31T00:00:00Z",
        ],
    )
    client = TestClient(app)
    body = client.get("/queries/SignedHashValidation").json()["body"]
    assert body["style_hashes"] == [{"id": "def-1", "yaml_sha256": "ab" * 32}]
    want = signed_hash_validation(
        style_hashes=[{"id": "def-1", "yaml_sha256": "ab" * 32}],
        counters=occupancy_counters(),
    )
    assert body["report_sha256"] == want["report_sha256"]
