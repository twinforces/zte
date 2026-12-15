# ObjectStoreDriver

## Why

PNG bytes should not travel through every JSON command. Content-addressed storage lets commitments name bytes.

## Contract

- `put(bytes) -> object_store_id` with `sha256` of those bytes (any file; PNG for images).
- `get(id) -> bytes`.
- Originals are immutable. Canonical cleaned ballots are **new** objects. Record `ZTE.ImageSubstitution`. Never overwrite. Ordinary marked originals are permissioned (auditor), not public.
