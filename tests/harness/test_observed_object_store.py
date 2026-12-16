"""ObjectStoreDriver meters are method.op. Digests are not series."""

from __future__ import annotations

from object_store import MemoryObjectStore, ObservedObjectStore, observe_store
from observability import MemoryObservabilityDriver


def test_observed_object_store_omits_digest() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryObjectStore()
    store = observe_store(inner, obs)
    digest = store.put(b"\x89PNG-not-a-real-png")
    got = store.get(digest)
    assert got.startswith(b"\x89PNG")
    assert observe_store(store, obs) is store
    names = [c["name"] for c in obs.counts]
    assert names == ["put.ObjectStoreDriver", "get.ObjectStoreDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert digest not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
    assert isinstance(store, ObservedObjectStore)
