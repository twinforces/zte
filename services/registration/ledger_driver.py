"""LedgerDriver adapters Jepsen talks to. Not extra DuckDB folders.

DuckDB is the laptop fake. Fabric is the first live impl. Both expose
append / query / list_facts / soft_delete. No hard_delete method.
"""

from __future__ import annotations

import json
import threading
from typing import Any, Protocol

from ledger import Ledger
from uuidv7 import uuidv7


FORBIDDEN_METHODS = (
    "hard_delete",
    "purge",
    "erase",
    "compact_with_drop",
    "privacy_purge",
)


class PartitionError(Exception):
    """Client-visible failure. Not a silent split-brain heal."""


class LedgerDriver(Protocol):
    """Append-only dual-control ink. Fabric, Duck, or any other backend."""

    def append(self, fact: dict[str, Any], idempotency_key: str | None = None) -> str: ...

    def query(self, fact_id: str) -> dict[str, Any]: ...

    def list_facts(self) -> list[dict[str, Any]]: ...

    def soft_delete(self, attribution: dict[str, Any]) -> str: ...


class ObservedLedgerDriver:
    """Meter identity is method.LedgerDriver. Fact ids are not tags."""

    def __init__(self, inner: LedgerDriver, obs: Any) -> None:
        self.inner = inner
        self.obs = obs

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def _call(self, method: str, fn: Any) -> Any:
        name = f"{method}.LedgerDriver"
        with self.obs.time(name):
            return fn()

    def append(self, fact: dict[str, Any], idempotency_key: str | None = None) -> str:
        return self._call(
            "append",
            lambda: self.inner.append(fact, idempotency_key=idempotency_key),
        )

    def query(self, fact_id: str) -> dict[str, Any]:
        return self._call("query", lambda: self.inner.query(fact_id))

    def list_facts(self) -> list[dict[str, Any]]:
        return self._call("list_facts", lambda: self.inner.list_facts())

    def soft_delete(self, attribution: dict[str, Any]) -> str:
        return self._call("soft_delete", lambda: self.inner.soft_delete(attribution))


def observe_ledger(inner: LedgerDriver, obs: Any) -> LedgerDriver:
    if isinstance(inner, ObservedLedgerDriver):
        return inner
    return ObservedLedgerDriver(inner, obs)


class DuckLedgerDriver:
    """Pytest fake of the LedgerDriver JSON port."""

    def __init__(self, path: str = ":memory:") -> None:
        self._lock = threading.Lock()
        self.ledger = Ledger(path)
        self.ledger.con.execute(
            """
            CREATE TABLE IF NOT EXISTS fact_seq (
              id VARCHAR PRIMARY KEY,
              seq INTEGER NOT NULL
            );
            """
        )

    def append(self, fact: dict[str, Any], idempotency_key: str | None = None) -> str:
        with self._lock:
            if idempotency_key:
                prior = self.ledger.idempotent(idempotency_key)
                if prior:
                    return prior
            fact_type = fact.get("@type") or fact.get("fact_type") or "ZTE.Fact"
            tx = self.ledger.append_fact(fact_type, dict(fact))
            nxt = self.ledger.con.execute(
                "SELECT COALESCE(MAX(seq), 0) + 1 FROM fact_seq"
            ).fetchone()[0]
            self.ledger.con.execute(
                "INSERT INTO fact_seq (id, seq) VALUES (?, ?)", [tx, nxt]
            )
            if idempotency_key:
                self.ledger.remember_idempotency(idempotency_key, tx)
            return tx

    def query(self, fact_id: str) -> dict[str, Any]:
        row = self.ledger.con.execute(
            "SELECT body_json FROM facts WHERE id = ?", [fact_id]
        ).fetchone()
        if not row:
            raise KeyError(fact_id)
        return json.loads(row[0])

    def list_facts(self) -> list[dict[str, Any]]:
        rows = self.ledger.con.execute(
            """
            SELECT f.body_json
            FROM facts f
            JOIN fact_seq s ON s.id = f.id
            ORDER BY s.seq
            """
        ).fetchall()
        return [json.loads(r[0]) for r in rows]

    def soft_delete(self, attribution: dict[str, Any]) -> str:
        if attribution.get("valid") is not False:
            raise ValueError("soft_delete requires valid=false")
        body = {
            **attribution,
            "@type": attribution.get("@type") or "ZTE.SoftDeleteAttribution",
            "valid": False,
        }
        body.setdefault("id", uuidv7())
        return self.append(body)


class PartitionedLedgerDriver:
    """Laptop nemesis: refuse append while partitioned. History is not rewritten."""

    def __init__(self, inner: LedgerDriver, obs: Any | None = None) -> None:
        self.inner = inner
        self.obs = obs
        self.partitioned = False

    def _refuse(self) -> None:
        if self.obs is not None:
            self.obs.count("partition.LedgerDriver", 1)
        raise PartitionError("partition: no silent split-brain")

    def partition(self) -> None:
        self.partitioned = True

    def heal(self) -> None:
        self.partitioned = False

    def append(self, fact: dict[str, Any], idempotency_key: str | None = None) -> str:
        if self.partitioned:
            self._refuse()
        if self.obs is None:
            return self.inner.append(fact, idempotency_key=idempotency_key)
        with self.obs.time("append.PartitionedLedgerDriver"):
            return self.inner.append(fact, idempotency_key=idempotency_key)

    def query(self, fact_id: str) -> dict[str, Any]:
        return self.inner.query(fact_id)

    def list_facts(self) -> list[dict[str, Any]]:
        return self.inner.list_facts()

    def soft_delete(self, attribution: dict[str, Any]) -> str:
        if self.partitioned:
            self._refuse()
        if self.obs is None:
            return self.inner.soft_delete(attribution)
        with self.obs.time("soft_delete.PartitionedLedgerDriver"):
            return self.inner.soft_delete(attribution)
