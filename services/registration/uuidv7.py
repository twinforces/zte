"""RFC 9562 UUIDv7 (lowercase). Architecture forbids UUIDv4 as the default PK."""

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
