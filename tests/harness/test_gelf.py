"""GELF ops logs. Graylog is a viewer. Handlers never import it."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from gelf import GelfLogDriver, MemoryLogDriver, NullLogDriver, from_env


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
