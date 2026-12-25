"""ObservabilityDriver: default sink is nowhere. Memory records CQRS HTTP."""

from __future__ import annotations

import json

import httpx
from fastapi.testclient import TestClient

from app import create_app
from http_helpers import cmd, commit_register
from dw_timer import error_rate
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
    with n.time("get.health"):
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
    assert "command.RegisterVoter" in obs.timers
    snap = obs.timers["command.RegisterVoter"].snapshot()
    assert snap.count >= 1
    assert snap.p95 >= 0


def test_precinct_mirror_query_meter_omits_precinct() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    pid = "p-should-not-appear"
    client.get("/queries/PrecinctMirror", params={"precinct_id": pid})
    names = [c["name"] for c in obs.counts]
    assert "query.PrecinctMirror" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert pid not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]
        assert "precinct_id" not in c["tags"]


def test_personal_status_query_meter_omits_voter_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    vid = "voter-should-not-appear"
    client.get("/queries/PersonalStatus", params={"id": vid})
    names = [c["name"] for c in obs.counts]
    assert "query.PersonalStatus" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert vid not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_public_aggregates_query_meter_omits_path() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    r = client.get("/queries/PublicAggregates")
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.PublicAggregates" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "/queries/PublicAggregates" not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_system_identification_query_meter_omits_path() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    r = client.get("/queries/SystemIdentification")
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.SystemIdentification" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "/queries/SystemIdentification" not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_first_name_frequencies_query_meter_omits_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    fake = "should-not-appear"
    client.get("/queries/FirstNameFrequencies", params={"id": fake})
    names = [c["name"] for c in obs.counts]
    assert "query.FirstNameFrequencies" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert fake not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_http_errors_count_separately_from_the_timer() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    bad = cmd(client, "HardDeleteVoter", "gov", {"record_id": "x"})
    assert bad.status_code == 400
    names = [c["name"] for c in obs.counts]
    assert "command.HardDeleteVoter" in names
    assert "command.HardDeleteVoter.error" in names
    err = next(c for c in obs.counts if c["name"] == "command.HardDeleteVoter.error")
    assert err["tags"]["status"] == "400"
    assert "id" not in err["tags"]
    assert "x" not in "".join(err["tags"].values())
    assert "command.HardDeleteVoter.success" not in names
    entries = sum(c["n"] for c in obs.counts if c["name"] == "command.HardDeleteVoter")
    errors = sum(c["n"] for c in obs.counts if c["name"] == "command.HardDeleteVoter.error")
    assert error_rate(errors, entries) == 1.0


def test_http_success_mark_is_not_an_error() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(create_app(":memory:", observability=obs))
    r = client.get("/health")
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "get.health" in names
    assert "get.health.success" in names
    assert "get.health.error" not in names
    entries = sum(c["n"] for c in obs.counts if c["name"] == "get.health")
    errors = sum(c["n"] for c in obs.counts if c["name"] == "get.health.error")
    assert error_rate(errors, entries) == 0.0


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


def test_otlp_time_posts_p95_without_ids() -> None:
    class _Sink(httpx.BaseTransport):
        def __init__(self) -> None:
            self.bodies: list[dict] = []

        def handle_request(self, request: httpx.Request) -> httpx.Response:
            self.bodies.append(json.loads(request.content.decode()))
            return httpx.Response(200, json={})

    sink = _Sink()
    client = httpx.Client(transport=sink, base_url="http://otlp.test")
    obs = OtlpObservabilityDriver("http://otlp.test", client=client)
    with obs.time("command.RegisterVoter"):
        pass
    body = sink.bodies[0]
    assert body["name"] == "command.RegisterVoter"
    assert "p95" in body
    assert "m1_rate" in body
    assert "m5_rate" in body
    assert "m15_rate" in body
    assert "duration_ns" in body
    assert "id" not in body["tags"]
    assert "path" not in body["tags"]
