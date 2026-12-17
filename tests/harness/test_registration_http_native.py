"""Go/Rust voter-list CQRS HTTP. Python remains the harness."""

from __future__ import annotations

import uuid
import httpx
import pytest

from native_cqrs import ROOT, need_bin, spawn

BINS = {
    "go": (
        ROOT / "services" / "registration" / "http-go" / "build" / "zte-registration-go",
        ROOT / "services" / "registration" / "http-go" / "build.sh",
        "go",
    ),
    "rust": (
        ROOT / "services" / "registration" / "http-rust" / "target" / "release" / "zte-registration-rust",
        ROOT / "services" / "registration" / "http-rust" / "build.sh",
        "cargo",
    ),
}


@pytest.fixture(params=["go", "rust"])
def reg(request):
    path, build, tool = BINS[request.param]
    binary = need_bin(path, build, tool)
    yield from spawn(binary)


def _cmd(base: str, name: str, actor: str, body: dict) -> httpx.Response:
    return httpx.post(
        f"{base}/commands/{name}",
        json={
            "meta": {
                "@type": "ZTE.CommandMeta",
                "idempotency_key": str(uuid.uuid4()),
                "issued_at": "2026-12-15T20:00:00Z",
                "actor_key_id": actor,
            },
            "body": body,
        },
        timeout=5,
    )


def _commit(base: str, given: str, family: str, precinct: str = "p1") -> str:
    r = _cmd(
        base,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": given,
            "family_name": family,
            "precinct_id": precinct,
        },
    )
    assert r.status_code == 200, r.text
    pid = r.json()["proposal_id"]
    assert r.json()["status"] == "pending"
    r2 = _cmd(base, "EndorsePending", "party-a", {"proposal_id": pid})
    assert r2.json()["status"] == "pending"
    r3 = _cmd(base, "EndorsePending", "party-b", {"proposal_id": pid})
    assert r3.status_code == 200, r3.text
    assert r3.json()["status"] == "accepted"
    return r3.json()["voter_id"]


def test_health_xml_hard_delete(reg: str) -> None:
    h = httpx.get(f"{reg}/health", timeout=5).json()
    assert h["ok"] is True
    assert h["service"] == "registration"
    assert h["runtime"] in ("go", "rust")
    bad = _cmd(reg, "HardDeleteVoter", "gov", {"record_id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = httpx.post(
        f"{reg}/commands/RegisterVoter",
        content=b"<roll/>",
        headers={"Content-Type": "application/xml"},
        timeout=5,
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"


def test_three_of_five_and_ack(reg: str) -> None:
    vid = _commit(reg, "Ada", "Lovelace")
    last = httpx.get(f"{reg}/queries/LastNameFrequencies", timeout=5)
    assert last.headers.get("cache-control") == "no-store"
    assert last.json()["body"]["rows"] == [{"lastname": "Lovelace", "count": 1}]
    first = httpx.get(f"{reg}/queries/FirstNameFrequencies", timeout=5).json()["body"]["rows"]
    assert first == [{"firstname": "Ada", "count": 1}]
    pub = httpx.get(f"{reg}/queries/PublicAggregates", timeout=5).json()["body"]
    assert pub["active_count"] == 1
    me = httpx.get(f"{reg}/queries/PersonalStatus", params={"id": vid}, timeout=5).json()["body"]
    assert me["@type"] == "ZTE.PersonalViewAck"
    assert "Lovelace" not in me.get("note", "")
    off = httpx.get(
        f"{reg}/queries/OfficialVoterRecord",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert off.status_code == 200
    assert off.json()["body"]["family_name"] == "Lovelace"
    leak = httpx.get(f"{reg}/queries/OfficialVoterRecord", params={"id": vid}, timeout=5)
    assert leak.status_code == 401


def test_cutoff_hides_new_from_mirror(reg: str) -> None:
    old = _commit(reg, "Old", "Name")
    r = _cmd(reg, "PublishRollCutoff", "gov", {"cutoff_at": "2026-12-15T20:00:01Z"})
    assert r.status_code == 200
    new = _commit(reg, "New", "Name")
    mirror = httpx.get(
        f"{reg}/queries/PrecinctMirror", params={"precinct_id": "p1"}, timeout=5
    ).json()["body"]
    ids = {v["id"] for v in mirror["voters"]}
    assert old in ids
    assert new not in ids
    assert mirror["cutoff_at"] == "2026-12-15T20:00:01Z"
