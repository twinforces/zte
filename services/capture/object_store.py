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


class ObservedObjectStore:
    """Meter identity is method.ObjectStoreDriver. Digests are not tags."""

    def __init__(self, inner: MemoryObjectStore, obs) -> None:
        self.inner = inner
        self.obs = obs

    def _call(self, method: str, fn):
        name = f"{method}.ObjectStoreDriver"
        with self.obs.span(name):
            out = fn()
        self.obs.count(name, 1)
        return out

    def put(self, data: bytes) -> str:
        return self._call("put", lambda: self.inner.put(data))

    def get(self, object_id: str) -> bytes:
        return self._call("get", lambda: self.inner.get(object_id))


def observe_store(inner: MemoryObjectStore, obs) -> MemoryObjectStore | ObservedObjectStore:
    if isinstance(inner, ObservedObjectStore):
        return inner
    return ObservedObjectStore(inner, obs)
