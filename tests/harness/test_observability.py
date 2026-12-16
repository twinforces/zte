"""ObservabilityDriver: default sink is nowhere. Memory records CQRS HTTP."""

from __future__ import annotations

import json

import httpx
from fastapi.testclient import TestClient

from app import create_app
from http_helpers import commit_register
from observability import (
    MemoryObservabilityDriver,
    NullObservabilityDriver,
    OtlpObservabilityDriver,
    cqrs_meter,
    from_env,
)


def test_null_sink_swallows() -> None:
    n = NullObservabilityDriver()
    n.count("get.health", 1, status="200")
    with n.span("get.health"):
        pass
    assert isinstance(from_env(), NullObservabilityDriver)


def test_cqrs_meter_is_method_dot_op_without_ids() -> None:
    assert cqrs_meter("/commands/RegisterVoter", "POST") == "command.RegisterVoter"
    assert cqrs_meter("/queries/ScanDisagreement", "GET") == "query.ScanDisagreement"
    assert cqrs_meter("/health", "GET") == "get.health"
    assert cqrs_meter("/objects/aabbccddeeff0011", "GET") == "get.objects"
    assert cqrs_meter("/objects", "PUT") == "put.objects"
    assert cqrs_meter("/writein-crops/crop-uuid-here", "GET") == "get.writein_crops"
    assert "aabbccddeeff0011" not in cqrs_meter("/objects/aabbccddeeff0011", "GET")
    assert "crop-uuid-here" not in cqrs_meter("/writein-crops/crop-uuid-here", "GET")


def test_register_records_on_memory_driver() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    commit_register(client, "Ada", "Lovelace")
    names = [c["name"] for c in obs.counts]
    assert "command.RegisterVoter" in names
    assert "zte.http" not in names
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]
        blob = c["name"] + "".join(c["tags"].values())
        assert "Ada" not in blob
        assert "Lovelace" not in blob
    client.get("/queries/LastNameFrequencies", params={"id": "should-not-appear"})
    for c in obs.counts:
        blob = c["name"] + "".join(c["tags"].values())
        assert "should-not-appear" not in blob
    query_names = [c["name"] for c in obs.counts]
    assert "query.LastNameFrequencies" in query_names
    assert obs.spans
    health = client.get("/health").json()
    assert health["observability"] == "MemoryObservabilityDriver"
    assert "get.health" in [c["name"] for c in obs.counts]


def test_otlp_posts_meter_name_without_ids() -> None:
    class _Sink(httpx.BaseTransport):
        def __init__(self) -> None:
            self.bodies: list[dict] = []

        def handle_request(self, request: httpx.Request) -> httpx.Response:
            self.bodies.append(json.loads(request.content.decode()))
            return httpx.Response(200, json={})

    sink = _Sink()
    client = httpx.Client(transport=sink, base_url="http://otlp.test")
    obs = OtlpObservabilityDriver("http://otlp.test", client=client)
    obs.count("command.RegisterVoter", 1, status="200")
    assert sink.bodies[0]["name"] == "command.RegisterVoter"
    assert "id" not in sink.bodies[0]["tags"]
    assert "path" not in sink.bodies[0]["tags"]
    dead = OtlpObservabilityDriver(
        "http://otlp.test",
        client=httpx.Client(
            transport=httpx.MockTransport(lambda r: (_ for _ in ()).throw(httpx.ConnectError("down"))),
            base_url="http://otlp.test",
        ),
    )
    dead.count("command.RegisterVoter", 1)
