"""ObservabilityDriver: default sink is nowhere. Memory records CQRS HTTP."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from http_helpers import commit_register
from observability import (
    MemoryObservabilityDriver,
    NullObservabilityDriver,
    from_env,
)


def test_null_sink_swallows() -> None:
    n = NullObservabilityDriver()
    n.count("zte.http", 1, path="/health")
    with n.span("zte.http", path="/health"):
        pass
    assert isinstance(from_env(), NullObservabilityDriver)


def test_register_records_on_memory_driver() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    commit_register(client, "Ada", "Lovelace")
    names = [c["name"] for c in obs.counts]
    assert "zte.http" in names
    paths = [c["tags"].get("path") for c in obs.counts]
    assert any(p and p.startswith("/commands/") for p in paths)
    assert obs.spans
    health = client.get("/health").json()
    assert health["observability"] == "MemoryObservabilityDriver"
