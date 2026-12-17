"""Canary claim stores the bind hash, not U. Reveal after image commit."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from canary import checksum_id
from http_helpers import cmd
from bus import MemoryBusDriver
from observability import MemoryObservabilityDriver
from uuidv7 import uuidv7

HOUR = "2026-12-16T14:00:00Z"
U = "b2886ce1-1075-4432-bbaa-929e74afa4f9"
C = "coupon-secret-not-on-ballot"


def _client() -> TestClient:
    return TestClient(create_app(":memory:"))


def _stuff(client: TestClient, n: int = 2) -> list[str]:
    slips = [uuidv7() for _ in range(n)]
    r = cmd(
        client,
        "LoadCanaryEnvelope",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": HOUR,
            "slip_ids": slips,
        },
    )
    assert r.status_code == 200, r.text
    return slips


def test_record_canary_claim_command_meter_omits_bind() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    coupon = "coupon-should-not-appear"
    printed = "U-should-not-appear"
    cmd(
        client,
        "RecordCanaryClaim",
        "gov",
        {
            "precinct_id": "p-secret",
            "hour_window_start": HOUR,
            "slip_id": "slip-secret",
            "coupon_c": coupon,
            "printed_code": printed,
        },
    )
    names = [c["name"] for c in obs.counts]
    assert "command.RecordCanaryClaim" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert coupon not in blob
    assert printed not in blob
    assert "p-secret" not in blob
    assert "slip-secret" not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_load_canary_envelope_bus_omits_precinct() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryBusDriver()
    client = TestClient(
        create_app(":memory:", observability=obs, bus_driver=inner)
    )
    slips = [uuidv7(), uuidv7()]
    r = cmd(
        client,
        "LoadCanaryEnvelope",
        "gov",
        {
            "precinct_id": "p-secret",
            "hour_window_start": HOUR,
            "slip_ids": slips,
        },
    )
    assert r.status_code == 200, r.text
    assert inner.messages[-1]["stream"] == "zte:canary-tokens"
    assert inner.messages[-1]["payload"]["kind"] == "hour"
    assert "p-secret" not in str(inner.messages[-1]["payload"])
    assert slips[0] not in str(inner.messages[-1]["payload"])
    names = [c["name"] for c in obs.counts]
    assert "publish.BusDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "p-secret" not in blob
    assert slips[0] not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
    h = TestClient(create_app(":memory:")).get("/health").json()
    assert h["bus"] == "NullBusDriver"


def test_load_canary_envelope_bus_failure_does_not_unwind() -> None:
    class _Boom:
        def publish(self, stream: str, payload: dict) -> None:
            raise RuntimeError("bus down")

    client = TestClient(create_app(":memory:", bus_driver=_Boom()))
    slips = [uuidv7(), uuidv7()]
    r = cmd(
        client,
        "LoadCanaryEnvelope",
        "gov",
        {
            "precinct_id": "p-secret",
            "hour_window_start": HOUR,
            "slip_ids": slips,
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["stuffed"] == 2


def test_canary_envelope_status_query_meter_omits_precinct() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    pid = "p-should-not-appear"
    hour = "2026-12-16T14:00:00Z"
    client.get(
        "/queries/CanaryEnvelopeStatus",
        params={"precinct_id": pid, "hour_window_start": hour},
    )
    names = [c["name"] for c in obs.counts]
    assert "query.CanaryEnvelopeStatus" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert pid not in blob
    assert hour not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]
        assert "precinct_id" not in c["tags"]


def test_canary_page_query_meter_omits_bind_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    bind = "bind-should-not-appear"
    client.get("/queries/CanaryPage", params={"id": bind})
    names = [c["name"] for c in obs.counts]
    assert "query.CanaryPage" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert bind not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_claim_stores_bind_not_u() -> None:
    client = _client()
    slips = _stuff(client)
    r = cmd(
        client,
        "RecordCanaryClaim",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": HOUR,
            "slip_id": slips[0],
            "coupon_c": C,
            "printed_code": U,
        },
    )
    assert r.status_code == 200, r.text
    bind = r.json()["bind_sha256"]
    assert bind == checksum_id(C, U)
    assert U not in r.text or r.json()["body"]["bind_sha256"] == bind
    facts = client.app.state.ledger.con.execute(
        "SELECT body_json FROM facts WHERE fact_type = 'ZTE.CanaryClaim'"
    ).fetchall()
    blob = " ".join(row[0] for row in facts)
    assert U not in blob
    assert C not in blob
    stored_u = client.app.state.ledger.con.execute(
        "SELECT bind_sha256 FROM canary_claims"
    ).fetchone()[0]
    assert stored_u == bind
    env = client.get(
        "/queries/CanaryEnvelopeStatus",
        params={"precinct_id": "p1", "hour_window_start": HOUR},
    ).json()["body"]
    assert env["remaining"] == 1
    assert env["claimed"] == 1
    page = client.get("/queries/CanaryPage", params={"id": bind})
    assert page.status_code == 404


def test_early_reveal_has_no_page() -> None:
    client = _client()
    slips = _stuff(client)
    cmd(
        client,
        "RecordCanaryClaim",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": HOUR,
            "slip_id": slips[0],
            "coupon_c": C,
            "printed_code": U,
        },
    )
    r = cmd(
        client,
        "RevealCanary",
        "gov",
        {"coupon_c": C, "printed_code": U},
    )
    assert r.status_code == 409
    assert r.json()["code"] == "early_reveal"
    page = client.get(
        "/queries/CanaryPage", params={"id": checksum_id(C, U)}
    )
    assert page.status_code == 404


def test_reveal_after_commit_opens_page() -> None:
    client = _client()
    slips = _stuff(client)
    cmd(
        client,
        "RecordCanaryClaim",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": HOUR,
            "slip_id": slips[0],
            "coupon_c": C,
            "printed_code": U,
        },
    )
    note = cmd(client, "NoteImageCommitment", "gov", {"printed_code": U})
    assert note.status_code == 200
    r = cmd(
        client,
        "RevealCanary",
        "gov",
        {"coupon_c": C, "printed_code": U},
    )
    assert r.status_code == 200, r.text
    cid = r.json()["checksum_id"]
    assert cid == checksum_id(C, U)
    page = client.get("/queries/CanaryPage", params={"id": cid})
    assert page.status_code == 200
    assert page.json()["body"]["checksum_id"] == cid
    again = cmd(
        client,
        "RevealCanary",
        "gov",
        {"coupon_c": C, "printed_code": U},
    )
    assert again.status_code == 409
    other = cmd(
        client,
        "RecordCanaryClaim",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": HOUR,
            "slip_id": slips[1],
            "coupon_c": C,
            "printed_code": "11111111-1111-4111-8111-111111111111",
        },
    )
    assert other.status_code == 409
    assert other.json()["code"] == "coupon_spent"


def test_c_cannot_unlock_a_different_sheet() -> None:
    client = _client()
    slips = _stuff(client)
    cmd(
        client,
        "RecordCanaryClaim",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": HOUR,
            "slip_id": slips[0],
            "coupon_c": C,
            "printed_code": U,
        },
    )
    cmd(client, "NoteImageCommitment", "gov", {"printed_code": U})
    cmd(
        client,
        "NoteImageCommitment",
        "gov",
        {"printed_code": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"},
    )
    r = cmd(
        client,
        "RevealCanary",
        "gov",
        {
            "coupon_c": C,
            "printed_code": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        },
    )
    assert r.status_code == 409
    assert r.json()["code"] == "bind_mismatch"
