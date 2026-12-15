# 22 — Identity: class + UUIDv7

## Why

A YAML alias is a pointer **inside one file**. Across files, ledgers, Postgres, and OpenSearch you still need a stable key. **UUIDv7** is time-ordered (fits append-only facts) and does not require a central sequence. The unique pointer in the data space is **class + UUID**: `!ZTE.SelectionRegion` plus `0192...` is not the same object as `!ZTE.WireBallot` plus that same 128 bits.

JSON on the wire uses `"@type"` + `"id"`. YAML on disk uses a local tag and an `id` field; aliases may additionally name the node in-file (`&0192...` or a short anchor that equals the id).

Do not use serial integers, UUIDv4 as the default, or database-assigned ids that exist only after insert. Mint UUIDv7 in the writer (Python harness, designer, services) **before** persist.

## What is not a UUIDv7

Printed **ballot sheet codes** in registration marks may be shorter human/scanner codes. They are labels, not primary keys. Internally the sheet still has a UUIDv7. Wire `ballot_id` in CQRS JSON should be the UUID; the printed code is a separate field if needed.

SHA-256 of a PNG names **bytes**, not an object row. Keep both: file hash and object id.
