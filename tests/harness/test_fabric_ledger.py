"""Fabric LedgerDriver port tests (mock gateway). No live peer."""

from __future__ import annotations

import json

import httpx

from fastapi.testclient import TestClient

from app import create_app
from fabric_ledger import FABRIC_VERSION, FabricLedgerDriver
from http_helpers import commit_cmd, commit_register
from ledger import Ledger
from materialize import export_facts
from observability import MemoryObservabilityDriver


class _Transport(httpx.BaseTransport):
    def __init__(self) -> None:
        self.calls: list[httpx.Request] = []
        self.facts: dict[str, dict] = {}
        self.keys: dict[str, str] = {}

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        payload = json.loads(request.content.decode())
        assert payload["fabric_version"] == FABRIC_VERSION
        if request.url.path.endswith("/invoke"):
            key = payload.get("idempotency_key")
            if key and key in self.keys:
                return httpx.Response(200, json={"tx_id": self.keys[key]})
            fact = json.loads(payload["args"][0])
            self.facts[fact["id"]] = fact
            if key:
                self.keys[key] = fact["id"]
            return httpx.Response(200, json={"tx_id": fact["id"]})
        if payload.get("function") == "ListFacts":
            return httpx.Response(200, json={"result": list(self.facts.values())})
        fid = payload["args"][0]
        return httpx.Response(200, json={"result": self.facts[fid]})


def test_pin_matches_version_file() -> None:
    assert FABRIC_VERSION == "2.5.17"


def test_no_hard_delete_method_on_fabric_or_duckdb() -> None:
    assert not hasattr(FabricLedgerDriver, "hard_delete")
    assert not hasattr(Ledger, "hard_delete")
    assert not hasattr(FabricLedgerDriver, "purge")
    assert not hasattr(Ledger, "purge")


def test_append_and_query_round_trip() -> None:
    t = _Transport()
    client = httpx.Client(transport=t, base_url="http://fabric.test")
    drv = FabricLedgerDriver("http://fabric.test", client=client)
    tx = drv.append({"@type": "ZTE.RegisterVoter", "id": "fact-1", "voter_id": "v1"})
    assert tx == "fact-1"
    got = drv.query("fact-1")
    assert got["@type"] == "ZTE.RegisterVoter"
    assert got["voter_id"] == "v1"


def test_fabric_gateway_meters_omit_fact_ids() -> None:
    t = _Transport()
    obs = MemoryObservabilityDriver()
    client = httpx.Client(transport=t, base_url="http://fabric.test")
    drv = FabricLedgerDriver(
        "http://fabric.test", client=client, observability=obs
    )
    drv.append({"@type": "ZTE.RegisterVoter", "id": "fact-obs", "voter_id": "v-secret"})
    drv.query("fact-obs")
    names = [c["name"] for c in obs.counts]
    assert names == ["invoke.FabricLedgerDriver", "query.FabricLedgerDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "fact-obs" not in blob
    assert "v-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_fabric_append_idempotency_key_retries() -> None:
    t = _Transport()
    client = httpx.Client(transport=t, base_url="http://fabric.test")
    drv = FabricLedgerDriver("http://fabric.test", client=client)
    fact = {"@type": "ZTE.RegisterVoter", "id": "fact-retry", "voter_id": "v-retry"}
    a = drv.append(fact, idempotency_key="k1")
    b = drv.append({**fact, "id": "fact-retry-other"}, idempotency_key="k1")
    assert a == b
    assert len(t.facts) == 1


def test_list_facts_from_gateway() -> None:
    t = _Transport()
    client = httpx.Client(transport=t, base_url="http://fabric.test")
    drv = FabricLedgerDriver("http://fabric.test", client=client)
    drv.append({"@type": "ZTE.RegisterVoter", "id": "fact-2", "voter_id": "v2"})
    listed = drv.list_facts()
    assert listed[0]["id"] == "fact-2"


def test_fabric_export_is_uniform_json_array() -> None:
    blob = export_facts(
        [{"id": "f1", "@type": "ZTE.RegisterVoter", "voter_id": "v1"}]
    )
    rows = json.loads(blob)
    assert rows[0]["id"] == "f1"
    assert rows[0]["fact_type"] == "ZTE.RegisterVoter"
    body = json.loads(rows[0]["body_json"])
    assert body["voter_id"] == "v1"


def test_registration_stamps_fabric_observability() -> None:
    t = _Transport()
    obs = MemoryObservabilityDriver()
    http = httpx.Client(transport=t, base_url="http://fabric.test")
    drv = FabricLedgerDriver("http://fabric.test", client=http)
    client = TestClient(create_app(":memory:", fabric_driver=drv, observability=obs))
    commit_register(client, "Ada", "Lovelace", "p1")
    names = [c["name"] for c in obs.counts]
    assert "invoke.FabricLedgerDriver" in names
    assert "append.LedgerDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "Ada" not in blob
    assert "Lovelace" not in blob
    health = client.get("/health").json()
    assert health["ledger"] == "fabric"


def test_registration_ledger_wrap_is_idempotent() -> None:
    from ledger_driver import ObservedLedgerDriver, observe_ledger

    t = _Transport()
    obs = MemoryObservabilityDriver()
    http = httpx.Client(transport=t, base_url="http://fabric.test")
    drv = FabricLedgerDriver("http://fabric.test", client=http, observability=obs)
    wrapped = observe_ledger(drv, obs)
    assert observe_ledger(wrapped, obs) is wrapped
    assert isinstance(wrapped, ObservedLedgerDriver)


def test_empty_duckdb_rebuilds_roll_and_contests_from_fabric() -> None:
    t = _Transport()
    http = httpx.Client(transport=t, base_url="http://fabric.test")
    drv = FabricLedgerDriver("http://fabric.test", client=http)
    first = TestClient(create_app(":memory:", fabric_driver=drv))
    commit_register(first, "Ada", "Lovelace", "p1")
    commit_cmd(
        first,
        "DefineContest",
        {"kind": "candidate_office", "name": "Mayor"},
    )
    second = TestClient(create_app(":memory:", fabric_driver=drv))
    last = second.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    assert any(row.get("lastname") == "Lovelace" and row.get("count") == 1 for row in last)
    contests = second.get(
        "/queries/ListContests",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["contests"]
    assert any(c.get("name") == "Mayor" for c in contests)


def test_append_fact_writes_fabric_then_duckdb() -> None:
    t = _Transport()
    client = httpx.Client(transport=t, base_url="http://fabric.test")
    led = Ledger(":memory:")
    led.attach_fabric(FabricLedgerDriver("http://fabric.test", client=client))
    fid = led.append_fact("ZTE.RegisterVoter", {"@type": "ZTE.RegisterVoter", "voter_id": "v1"})
    assert t.facts[fid]["voter_id"] == "v1"
    row = led.con.execute("SELECT fact_type FROM facts WHERE id = ?", [fid]).fetchone()
    assert row[0] == "ZTE.RegisterVoter"


def test_soft_delete_requires_valid_false() -> None:
    t = _Transport()
    client = httpx.Client(transport=t, base_url="http://fabric.test")
    drv = FabricLedgerDriver("http://fabric.test", client=client)
    try:
        drv.soft_delete({"record_id": "v1", "valid": True})
        raise AssertionError("must refuse valid=true")
    except ValueError as e:
        assert "valid=false" in str(e)
    tx = drv.soft_delete({"record_id": "v1", "valid": False, "id": "sd-1"})
    assert tx == "sd-1"
    assert t.facts["sd-1"]["valid"] is False
