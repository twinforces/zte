# ObjectStoreDriver

## Why

PNG bytes should not travel through every JSON command. Content-addressed storage lets commitments name bytes.

## Contract

- `put_png(bytes) -> object_store_id` with `png_sha256`.
- `get(id) -> bytes`.
- Originals are immutable. Canonical replacements are new objects with a derivation pointer, never overwrites.
