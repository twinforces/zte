"""GELF ops logs. Graylog is a viewer. Handlers never import it."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app import create_app
from gelf import GelfLogDriver, MemoryLogDriver, NullLogDriver, from_env
from http_helpers import cmd
from observability import MemoryObservabilityDriver, observe_http


def test_null_log_swallows() -> None:
    NullLogDriver().log("ignored")
    old = os.environ.pop("ZTE_GELF_UDP", None)
    try:
        assert isinstance(from_env(), NullLogDriver)
    finally:
        if old is not None:
            os.environ["ZTE_GELF_UDP"] = old


def test_gelf_udp_packet_omits_ids() -> None:
    sent: list[tuple[bytes, tuple[str, int]]] = []
    drv = GelfLogDriver("127.0.0.1", 12201, send=lambda data, addr: sent.append((data, addr)))
    drv.log("scan hopper empty")
    assert len(sent) == 1
    data, addr = sent[0]
    assert addr == ("127.0.0.1", 12201)
    doc = json.loads(data.decode("utf-8"))
    assert doc["version"] == "1.1"
    assert doc["host"] == "zte"
    assert doc["short_message"] == "scan hopper empty"
    assert doc["level"] == 6
    blob = json.dumps(doc)
    assert "id" not in doc
    assert "path" not in doc
    assert "voter_id" not in blob
    mem = MemoryLogDriver()
    mem.log("scan hopper empty", level=4)
    assert mem.lines[0]["level"] == 4
    assert mem.lines[0]["short_message"] == "scan hopper empty"


def test_http_5xx_logs_meter_name_without_path() -> None:
    obs = MemoryObservabilityDriver()
    log = MemoryLogDriver()
    app = FastAPI()

    @app.middleware("http")
    async def mw(request, call_next):
        return await observe_http(obs, request, call_next, log=log)

    @app.get("/queries/PersonalStatus")
    def boom():
        return JSONResponse({"ok": False}, status_code=500)

    client = TestClient(app)
    r = client.get("/queries/PersonalStatus", params={"id": "voter-secret"})
    assert r.status_code == 500
    assert log.lines[0]["short_message"] == "query.PersonalStatus 500"
    assert log.lines[0]["level"] == 3
    blob = json.dumps(log.lines)
    assert "voter-secret" not in blob
    assert "/queries/PersonalStatus" not in blob


def test_http_5xx_exception_logs_without_path() -> None:
    obs = MemoryObservabilityDriver()
    log = MemoryLogDriver()
    app = FastAPI()

    @app.middleware("http")
    async def mw(request, call_next):
        return await observe_http(obs, request, call_next, log=log)

    @app.get("/queries/PublicAggregates")
    def crash():
        raise RuntimeError("boom")

    client = TestClient(app, raise_server_exceptions=False)
    r = client.get("/queries/PublicAggregates")
    assert r.status_code == 500
    assert log.lines[0]["short_message"] == "query.PublicAggregates 500"
    names = [c["name"] for c in obs.counts]
    assert "query.PublicAggregates.error" in names


def test_http_4xx_does_not_gelf() -> None:
    log = MemoryLogDriver()
    client = TestClient(create_app(":memory:", log=log))
    bad = cmd(client, "HardDeleteVoter", "gov", {"record_id": "x"})
    assert bad.status_code == 400
    assert log.lines == []


def test_gelf_send_failure_does_not_raise() -> None:
    def _boom(_data: bytes, _addr: tuple[str, int]) -> None:
        raise OSError("udp down")

    GelfLogDriver("127.0.0.1", 12201, send=_boom).log("still going")


_GRAYLOG_IMPORT = re.compile(r"^(?:from|import)\s+graylog\b", re.M)


def test_handlers_do_not_import_graylog() -> None:
    root = Path(__file__).resolve().parents[2] / "services"
    hits: list[str] = []
    for path in root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if _GRAYLOG_IMPORT.search(text):
            hits.append(str(path.relative_to(root.parent)))
    assert hits == []
