"""Thin Fabric LedgerDriver.

Why thin: CQRS documents stay JSON. Fabric is the first *implementation*
of append-only dual-control ink, not a private dialect. Why HTTP to a
gateway: the Go SDK is not the product; tests mock this port. Why no
hard_delete method: that method would be a bug.

Pin: infra/fabric/VERSION (Hyperledger Fabric 2.5 LTS).
Jepsen talks to this port (`tests/harness/test_jepsen_ledger.py`); the laptop fake is DuckLedgerDriver.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from uuidv7 import uuidv7

# Keep in lockstep with infra/fabric/VERSION
FABRIC_VERSION = (
    Path(__file__).resolve().parents[2] / "infra" / "fabric" / "VERSION"
).read_text(encoding="utf-8").strip()


class FabricLedgerDriver:
    def __init__(
        self,
        gateway_url: str,
        channel: str = "zte",
        chaincode: str = "zte-ledger",
        client: httpx.Client | None = None,
        observability: Any | None = None,
    ) -> None:
        self.gateway_url = gateway_url.rstrip("/")
        self.channel = channel
        self.chaincode = chaincode
        self._client = client or httpx.Client()
        self.obs = observability

    def append(self, fact: dict[str, Any], idempotency_key: str | None = None) -> str:
        body = dict(fact)
        body.setdefault("id", uuidv7())
        tx = self._invoke(
            "AppendFact",
            [json.dumps(body)],
            idempotency_key=idempotency_key,
        )
        return tx or body["id"]

    def query(self, fact_id: str) -> dict[str, Any]:
        raw = self._query("GetFact", [fact_id])
        if isinstance(raw, dict):
            return raw
        return json.loads(raw)

    def list_facts(self) -> list[dict[str, Any]]:
        raw = self._query("ListFacts", [])
        if raw is None:
            return []
        if isinstance(raw, list):
            return list(raw)
        if isinstance(raw, str):
            parsed = json.loads(raw)
            return list(parsed) if isinstance(parsed, list) else []
        return []

    def soft_delete(self, attribution: dict[str, Any]) -> str:
        if attribution.get("valid") is not False:
            raise ValueError("soft_delete requires valid=false")
        body = {
            **attribution,
            "@type": attribution.get("@type") or "ZTE.SoftDeleteAttribution",
            "valid": False,
        }
        return self.append(body)

    def _invoke(
        self,
        function: str,
        args: list[str],
        idempotency_key: str | None = None,
    ) -> str:
        payload: dict[str, Any] = {
            "channel": self.channel,
            "chaincode": self.chaincode,
            "function": function,
            "args": args,
            "fabric_version": FABRIC_VERSION,
        }
        if idempotency_key:
            payload["idempotency_key"] = idempotency_key

        def invoke() -> dict:
            r = self._client.post(
                f"{self.gateway_url}/invoke",
                json=payload,
            )
            r.raise_for_status()
            return r.json()

        if self.obs is not None:
            with self.obs.time("invoke.FabricLedgerDriver"):
                data = invoke()
        else:
            data = invoke()
        return data.get("tx_id") or data.get("ledger_tx_id") or ""

    def _query(self, function: str, args: list[str]) -> Any:
        body = {
            "channel": self.channel,
            "chaincode": self.chaincode,
            "function": function,
            "args": args,
            "fabric_version": FABRIC_VERSION,
        }

        def query() -> Any:
            r = self._client.post(f"{self.gateway_url}/query", json=body)
            r.raise_for_status()
            return r.json().get("result")

        if self.obs is not None:
            with self.obs.time("query.FabricLedgerDriver"):
                return query()
        return query()
