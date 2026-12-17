"""gRPC second binding. Forwards to the REST+JSON FastAPI app.

JSON/NIST documents stay in json_body. RPC names are Command and Query only.
Handlers must not import a gRPC SDK.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import grpc
from fastapi.testclient import TestClient

from wire import (
    decode_command_request,
    decode_query_request,
    encode_reply,
)

SERVICE = "zte.cqrs.Cqrs"


def _command(client: TestClient, raw: bytes, _context: Any) -> bytes:
    req = decode_command_request(raw)
    name = req["name"]
    try:
        envelope = json.loads(req["json_body"] or "{}")
    except json.JSONDecodeError:
        return encode_reply(400, json.dumps({"@type": "ZTE.Error", "code": "bad_json"}))
    if not isinstance(envelope, dict):
        return encode_reply(400, json.dumps({"@type": "ZTE.Error", "code": "bad_json"}))
    if "body" not in envelope:
        envelope = {"body": envelope}
    meta = envelope.setdefault("meta", {})
    if req["actor_key_id"]:
        meta["actor_key_id"] = req["actor_key_id"]
    if req["idempotency_key"]:
        meta["idempotency_key"] = req["idempotency_key"]
    r = client.post(
        f"/commands/{name}",
        json=envelope,
        headers={"X-ZTE-Actor-Key-Id": req["actor_key_id"] or "gov"},
    )
    return encode_reply(r.status_code, r.text)


def _query(client: TestClient, raw: bytes, _context: Any) -> bytes:
    req = decode_query_request(raw)
    params: dict[str, str] = {}
    if req["id"]:
        params["id"] = req["id"]
    if req["precinct_id"]:
        params["precinct_id"] = req["precinct_id"]
    r = client.get(
        f"/queries/{req['name']}",
        params=params or None,
        headers={"X-ZTE-Actor-Key-Id": req["actor_key_id"] or "gov"},
    )
    return encode_reply(r.status_code, r.text)


def add_cqrs(server: grpc.Server, app: Any) -> None:
    client = TestClient(app)
    handler = grpc.method_handlers_generic_handler(
        SERVICE,
        {
            "Command": grpc.unary_unary_rpc_method_handler(
                lambda raw, ctx: _command(client, raw, ctx),
                request_deserializer=lambda b: b,
                response_serializer=lambda b: b,
            ),
            "Query": grpc.unary_unary_rpc_method_handler(
                lambda raw, ctx: _query(client, raw, ctx),
                request_deserializer=lambda b: b,
                response_serializer=lambda b: b,
            ),
        },
    )
    server.add_generic_rpc_handlers((handler,))


def serve(app: Any, bind: str = "127.0.0.1:0") -> tuple[grpc.Server, int]:
    server = grpc.server(ThreadPoolExecutor(max_workers=4))
    add_cqrs(server, app)
    port = server.add_insecure_port(bind)
    server.start()
    return server, port
