"""Ops logs: GELF UDP to Graylog. Not the ledger. Not metrics.

Default is Null. Pytest never boots Graylog. Handlers must not import a
Graylog client. Election-meaningful events stay NIST EEL, not this path.
"""

from __future__ import annotations

import json
import os
import socket
from typing import Any, Protocol


class LogDriver(Protocol):
    def log(self, short_message: str, *, level: int = 6) -> None: ...


class NullLogDriver:
    """Stub. Ops lines vanish. Pytest default."""

    def log(self, short_message: str, *, level: int = 6) -> None:
        del short_message, level


class MemoryLogDriver:
    """Harness fake. Same GELF fields, no UDP."""

    def __init__(self) -> None:
        self.lines: list[dict[str, Any]] = []

    def log(self, short_message: str, *, level: int = 6) -> None:
        self.lines.append(_gelf(short_message, level))


class GelfLogDriver:
    """UDP GELF 1.1. Export failure must not unwind a command."""

    def __init__(self, host: str, port: int, send: Any | None = None) -> None:
        self.host = host
        self.port = port
        self._send = send or _udp_send

    def log(self, short_message: str, *, level: int = 6) -> None:
        payload = json.dumps(_gelf(short_message, level), separators=(",", ":"))
        try:
            self._send(payload.encode("utf-8"), (self.host, self.port))
        except Exception:
            return


def _gelf(short_message: str, level: int) -> dict[str, Any]:
    return {
        "version": "1.1",
        "host": "zte",
        "short_message": short_message,
        "level": int(level),
        "_facility": "zte",
    }


def _udp_send(data: bytes, addr: tuple[str, int]) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.sendto(data, addr)
    finally:
        sock.close()


def from_env() -> LogDriver:
    raw = os.environ.get("ZTE_GELF_UDP", "").strip()
    if not raw:
        return NullLogDriver()
    host, _, port_s = raw.rpartition(":")
    if not host or not port_s:
        return NullLogDriver()
    return GelfLogDriver(host, int(port_s))
