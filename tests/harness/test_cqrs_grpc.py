"""gRPC is a second binding of the same JSON documents. RPC names omit ids."""

from __future__ import annotations

import json

import grpc
from app import create_app
from bind import serve
from observability import MemoryObservabilityDriver
from wire import (
    decode_command_request,
    decode_reply,
    encode_command_request,
    encode_query_request,
)


def test_json_body_round_trips_without_private_fields() -> None:
    body = json.dumps({"@type": "ZTE.RegisterVoter", "given_name": "Ada"})
    raw = encode_command_request("RegisterVoter", body, "gov", "idem-1")
    got = decode_command_request(raw)
    assert got["name"] == "RegisterVoter"
    assert json.loads(got["json_body"])["@type"] == "ZTE.RegisterVoter"
    assert "marks" not in got


def test_grpc_query_meter_omits_id() -> None:
    obs = MemoryObservabilityDriver()
    app = create_app(":memory:", observability=obs)
    server, port = serve(app)
    try:
        chan = grpc.insecure_channel(f"127.0.0.1:{port}")
        query = chan.unary_unary(
            "/zte.cqrs.Cqrs/Query",
            request_serializer=lambda b: b,
            response_deserializer=lambda b: b,
        )
        raw = query(
            encode_query_request(
                "PublicAggregates",
                id="voter-secret",
                actor_key_id="gov",
            ),
            timeout=5,
        )
        reply = decode_reply(raw)
        assert reply["http_status"] == 200, reply
        names = [c["name"] for c in obs.counts]
        assert "query.PublicAggregates" in names
        blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
        assert "voter-secret" not in blob
        for c in obs.counts:
            assert "id" not in c["tags"]
            assert "path" not in c["tags"]
    finally:
        server.stop(0)


def test_grpc_command_meter_omits_payload() -> None:
    obs = MemoryObservabilityDriver()
    app = create_app(":memory:", observability=obs)
    server, port = serve(app)
    try:
        chan = grpc.insecure_channel(f"127.0.0.1:{port}")
        command = chan.unary_unary(
            "/zte.cqrs.Cqrs/Command",
            request_serializer=lambda b: b,
            response_deserializer=lambda b: b,
        )
        envelope = {
            "meta": {
                "@type": "ZTE.CommandMeta",
                "idempotency_key": "idem-secret",
                "issued_at": "2026-12-16T20:00:00Z",
                "actor_key_id": "gov",
            },
            "body": {
                "@type": "ZTE.RegisterVoter",
                "given_name": "Ada-secret",
                "family_name": "Lovelace-secret",
                "precinct_id": "p-secret",
            },
        }
        raw = command(
            encode_command_request(
                "RegisterVoter",
                json.dumps(envelope),
                "gov",
                "idem-secret",
            ),
            timeout=5,
        )
        reply = decode_reply(raw)
        assert reply["http_status"] == 200, reply
        names = [c["name"] for c in obs.counts]
        assert "command.RegisterVoter" in names
        blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
        assert "Ada-secret" not in blob
        assert "p-secret" not in blob
        assert "idem-secret" not in blob
        for c in obs.counts:
            assert "id" not in c["tags"]
    finally:
        server.stop(0)
