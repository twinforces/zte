"""Content-addressed PNG store. Originals are immutable."""

from __future__ import annotations

import hashlib


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class MemoryObjectStore:
    def __init__(self) -> None:
        self._blobs: dict[str, bytes] = {}

    def put(self, data: bytes) -> str:
        digest = sha256_hex(data)
        self._blobs.setdefault(digest, data)
        return digest

    def get(self, object_id: str) -> bytes:
        if object_id not in self._blobs:
            raise KeyError(object_id)
        return self._blobs[object_id]
