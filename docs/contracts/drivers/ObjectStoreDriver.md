# ObjectStoreDriver

## Why

PNG bytes should not travel through every JSON command. Content-addressed storage lets commitments name bytes.

## Contract

- `put(bytes) -> object_store_id` with `sha256` of those bytes (any file; PNG for images).
- `get(id) -> bytes`.
- Originals are immutable. The published raster is a **new** object from `canonicalize_then_strip` (oriented camera, overlay gone), not occupancy painted from the dual-scan wire. Record `ZTE.ImageSubstitution`. Ordinary marked originals are permissioned (auditor), not public. The capture host that saw the PNG is still a ballot box.

Meters wrap the port as `put.ObjectStoreDriver` / `get.ObjectStoreDriver` (`ObservedObjectStore`). Digests are not tags.
