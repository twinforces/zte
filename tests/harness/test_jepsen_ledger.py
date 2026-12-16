"""Jepsen-style LedgerDriver suite. One laptop. Not extra folders."""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from fabric_ledger import FabricLedgerDriver
from ledger import Ledger
from ledger_driver import (
    FORBIDDEN_METHODS,
    DuckLedgerDriver,
    ObservedLedgerDriver,
    PartitionError,
    PartitionedLedgerDriver,
)
from observability import MemoryObservabilityDriver


class _FabricGateway(httpx.BaseTransport):
    """Thread-safe mock gateway. Same JSON as FabricLedgerDriver."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.facts: dict[str, dict] = {}
        self.order: list[str] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode())
        with self._lock:
            if request.url.path.endswith("/invoke"):
                fact = json.loads(payload["args"][0])
                self.facts[fact["id"]] = fact
                self.order.append(fact["id"])
                return httpx.Response(200, json={"tx_id": fact["id"]})
            if payload.get("function") == "ListFacts":
                return httpx.Response(
                    200,
                    json={"result": [self.facts[i] for i in self.order]},
                )
            fid = payload["args"][0]
            return httpx.Response(200, json={"result": self.facts[fid]})


def _fabric_driver() -> FabricLedgerDriver:
    gw = _FabricGateway()
    client = httpx.Client(transport=gw, base_url="http://fabric.test")
    return FabricLedgerDriver("http://fabric.test", client=client)


def test_forbidden_methods_are_absent() -> None:
    for cls in (
        DuckLedgerDriver,
        FabricLedgerDriver,
        Ledger,
        ObservedLedgerDriver,
        PartitionedLedgerDriver,
    ):
        for name in FORBIDDEN_METHODS:
            assert not hasattr(cls, name), f"{cls.__name__}.{name}"


def test_concurrent_soft_delete_keeps_every_attribution() -> None:
    drv = DuckLedgerDriver()
    voter = drv.append(
        {
            "@type": "ZTE.RegisterVoter",
            "voter_id": "v1",
            "valid": True,
        }
    )
    barrier = threading.Barrier(8)

    def once(i: int) -> str:
        barrier.wait()
        return drv.soft_delete(
            {
                "record_id": "v1",
                "valid": False,
                "reason": f"attempt-{i}",
                "actor_key_id": "gov",
            }
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        txs = list(pool.map(once, range(8)))
    assert len(txs) == 8
    assert len(set(txs)) == 8
    facts = drv.list_facts()
    deletes = [f for f in facts if f.get("@type") == "ZTE.SoftDeleteAttribution"]
    assert len(deletes) == 8
    assert {d["reason"] for d in deletes} == {f"attempt-{i}" for i in range(8)}
    assert drv.query(voter)["valid"] is True
    for tx in txs:
        assert drv.query(tx)["valid"] is False


def test_concurrent_soft_delete_on_fabric_gateway_mock() -> None:
    drv = _fabric_driver()
    voter = drv.append(
        {
            "@type": "ZTE.RegisterVoter",
            "voter_id": "v-fab",
            "valid": True,
        }
    )
    barrier = threading.Barrier(8)

    def once(i: int) -> str:
        barrier.wait()
        return drv.soft_delete(
            {
                "record_id": "v-fab",
                "valid": False,
                "reason": f"attempt-{i}",
                "actor_key_id": "gov",
            }
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        txs = list(pool.map(once, range(8)))
    assert len(txs) == 8
    assert len(set(txs)) == 8
    facts = drv.list_facts()
    deletes = [f for f in facts if f.get("@type") == "ZTE.SoftDeleteAttribution"]
    assert len(deletes) == 8
    assert {d["reason"] for d in deletes} == {f"attempt-{i}" for i in range(8)}
    assert drv.query(voter)["valid"] is True
    for tx in txs:
        assert drv.query(tx)["valid"] is False


def test_crash_restart_keeps_facts(tmp_path) -> None:
    path = str(tmp_path / "jepsen.duckdb")
    drv = DuckLedgerDriver(path)
    fid = drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "v-crash"})
    del drv
    again = DuckLedgerDriver(path)
    got = again.query(fid)
    assert got["voter_id"] == "v-crash"
    assert len(again.list_facts()) == 1


def test_retry_is_idempotent() -> None:
    drv = DuckLedgerDriver()
    fact = {"@type": "ZTE.RegisterVoter", "voter_id": "v-retry"}
    a = drv.append(fact, idempotency_key="k1")
    b = drv.append({**fact, "id": a}, idempotency_key="k1")
    assert a == b
    assert len(drv.list_facts()) == 1


def test_order_is_ledger_sequence_not_issued_at() -> None:
    drv = DuckLedgerDriver()
    first = drv.append(
        {
            "@type": "ZTE.RegisterVoter",
            "voter_id": "late-clock",
            "issued_at": "2099-01-01T00:00:00Z",
        }
    )
    second = drv.append(
        {
            "@type": "ZTE.RegisterVoter",
            "voter_id": "early-clock",
            "issued_at": "1999-01-01T00:00:00Z",
        }
    )
    ids = [f["id"] for f in drv.list_facts()]
    assert ids == [first, second]
    by_claim = sorted(drv.list_facts(), key=lambda f: f["issued_at"])
    assert [f["id"] for f in by_claim] == [second, first]


def test_fabric_order_is_ledger_sequence_not_issued_at() -> None:
    drv = _fabric_driver()
    first = drv.append(
        {
            "@type": "ZTE.RegisterVoter",
            "voter_id": "fab-late-clock",
            "issued_at": "2099-01-01T00:00:00Z",
        }
    )
    second = drv.append(
        {
            "@type": "ZTE.RegisterVoter",
            "voter_id": "fab-early-clock",
            "issued_at": "1999-01-01T00:00:00Z",
        }
    )
    ids = [f["id"] for f in drv.list_facts()]
    assert ids == [first, second]
    by_claim = sorted(drv.list_facts(), key=lambda f: f["issued_at"])
    assert [f["id"] for f in by_claim] == [second, first]


def test_partition_refuses_soft_delete() -> None:
    inner = DuckLedgerDriver()
    drv = PartitionedLedgerDriver(inner)
    kept = drv.append(
        {"@type": "ZTE.RegisterVoter", "voter_id": "v-part", "valid": True}
    )
    drv.partition()
    with pytest.raises(PartitionError):
        drv.soft_delete(
            {
                "record_id": "v-part",
                "valid": False,
                "reason": "during-partition",
                "actor_key_id": "gov",
            }
        )
    drv.heal()
    tx = drv.soft_delete(
        {
            "record_id": "v-part",
            "valid": False,
            "reason": "after-heal",
            "actor_key_id": "gov",
        }
    )
    assert drv.query(kept)["valid"] is True
    assert drv.query(tx)["valid"] is False
    reasons = [
        f["reason"]
        for f in drv.list_facts()
        if f.get("@type") == "ZTE.SoftDeleteAttribution"
    ]
    assert reasons == ["after-heal"]


def test_partition_refuses_soft_delete_on_fabric_gateway_mock() -> None:
    drv = PartitionedLedgerDriver(_fabric_driver())
    kept = drv.append(
        {"@type": "ZTE.RegisterVoter", "voter_id": "v-fab-part", "valid": True}
    )
    drv.partition()
    with pytest.raises(PartitionError):
        drv.soft_delete(
            {
                "record_id": "v-fab-part",
                "valid": False,
                "reason": "during-partition",
                "actor_key_id": "gov",
            }
        )
    drv.heal()
    tx = drv.soft_delete(
        {
            "record_id": "v-fab-part",
            "valid": False,
            "reason": "after-heal",
            "actor_key_id": "gov",
        }
    )
    assert drv.query(kept)["valid"] is True
    assert drv.query(tx)["valid"] is False
    reasons = [
        f["reason"]
        for f in drv.list_facts()
        if f.get("@type") == "ZTE.SoftDeleteAttribution"
    ]
    assert reasons == ["after-heal"]


def test_partition_is_explicit_failure_history_not_rewritten() -> None:
    inner = DuckLedgerDriver()
    drv = PartitionedLedgerDriver(inner)
    kept = drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "before"})
    drv.partition()
    with pytest.raises(PartitionError):
        drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "split-brain"})
    drv.heal()
    after = drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "after"})
    ids = [f["id"] for f in drv.list_facts()]
    assert ids == [kept, after]
    assert drv.query(kept)["voter_id"] == "before"


def test_partition_is_explicit_failure_on_fabric_gateway_mock() -> None:
    drv = PartitionedLedgerDriver(_fabric_driver())
    kept = drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "fab-before"})
    drv.partition()
    with pytest.raises(PartitionError):
        drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "fab-split"})
    drv.heal()
    after = drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "fab-after"})
    ids = [f["id"] for f in drv.list_facts()]
    assert ids == [kept, after]
    assert drv.query(kept)["voter_id"] == "fab-before"


def test_partition_counts_without_record_ids() -> None:
    obs = MemoryObservabilityDriver()
    drv = PartitionedLedgerDriver(DuckLedgerDriver(), obs=obs)
    drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "v-part-obs", "valid": True})
    drv.partition()
    with pytest.raises(PartitionError):
        drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "v-split"})
    with pytest.raises(PartitionError):
        drv.soft_delete(
            {
                "record_id": "v-part-obs",
                "valid": False,
                "reason": "during-partition",
                "actor_key_id": "gov",
            }
        )
    names = [c["name"] for c in obs.counts]
    assert names == [
        "append.PartitionedLedgerDriver",
        "partition.LedgerDriver",
        "partition.LedgerDriver",
    ]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "v-part-obs" not in blob
    assert "v-split" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_healed_soft_delete_timer_omits_record_ids() -> None:
    obs = MemoryObservabilityDriver()
    drv = PartitionedLedgerDriver(DuckLedgerDriver(), obs=obs)
    kept = drv.append(
        {"@type": "ZTE.RegisterVoter", "voter_id": "v-heal-obs", "valid": True}
    )
    drv.partition()
    drv.heal()
    drv.soft_delete(
        {
            "record_id": kept,
            "valid": False,
            "reason": "after-heal",
            "actor_key_id": "gov",
        }
    )
    names = [c["name"] for c in obs.counts]
    assert "soft_delete.PartitionedLedgerDriver" in names
    assert "partition.LedgerDriver" not in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert kept not in blob
    assert "v-heal-obs" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_ledger_soft_delete_meter_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    drv = ObservedLedgerDriver(DuckLedgerDriver(), obs)
    tx = drv.append(
        {"@type": "ZTE.RegisterVoter", "voter_id": "v-sd-obs", "valid": True}
    )
    drv.soft_delete(
        {
            "record_id": tx,
            "valid": False,
            "reason": "observed-soft-delete",
            "actor_key_id": "gov",
        }
    )
    names = [c["name"] for c in obs.counts]
    assert "soft_delete.LedgerDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert tx not in blob
    assert "v-sd-obs" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
        assert "path" not in c["tags"]


def test_observed_ledger_meters_method_dot_op_without_ids() -> None:
    obs = MemoryObservabilityDriver()
    drv = ObservedLedgerDriver(DuckLedgerDriver(), obs)
    tx = drv.append({"@type": "ZTE.RegisterVoter", "voter_id": "v-obs"})
    drv.query(tx)
    drv.list_facts()
    names = [c["name"] for c in obs.counts]
    assert names == [
        "append.LedgerDriver",
        "query.LedgerDriver",
        "list_facts.LedgerDriver",
    ]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert tx not in blob
    assert "v-obs" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
        assert "path" not in c["tags"]
