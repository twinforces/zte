"""RFC 9562 identifiers (lowercase).

Ledger facts, contests, voters: UUIDv7 (time-ordered, mint before persist).
Ballot sheet U: UUIDv4 (random). Version 7 embeds a Unix timestamp; a printed
or QR'd v7 would leak when the sheet was minted.
"""

from __future__ import annotations

import os
import time
import uuid


def uuidv7() -> str:
    unix_ts_ms = int(time.time() * 1000)
    b = bytearray(os.urandom(16))
    b[0] = (unix_ts_ms >> 40) & 0xFF
    b[1] = (unix_ts_ms >> 32) & 0xFF
    b[2] = (unix_ts_ms >> 24) & 0xFF
    b[3] = (unix_ts_ms >> 16) & 0xFF
    b[4] = (unix_ts_ms >> 8) & 0xFF
    b[5] = unix_ts_ms & 0xFF
    b[6] = (b[6] & 0x0F) | 0x70
    b[8] = (b[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(b)))


def uuidv4() -> str:
    """Random sheet U. Not a ledger primary key."""
    return str(uuid.uuid4())


def uuid_version(value: str) -> int | None:
    try:
        return uuid.UUID(value).version
    except ValueError:
        return None
