# 22 — Identity: class + UUIDv7

## Why

A YAML alias is a pointer **inside one file**. Across files, ledgers, DuckDB, and OpenSearch you still need a stable key. **[UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-7)** ([RFC 9562](https://www.rfc-editor.org/rfc/rfc9562.html) §5.7) is time-ordered (fits append-only facts) and does not require a central sequence. The unique pointer in the data space is **class + UUID**: `!ZTE.SelectionRegion` plus `0192...` is not the same object as `!ZTE.WireBallot` plus that same 128 bits.

JSON on the wire uses `"@type"` + `"id"`. YAML on disk uses a local tag and an `id` field; aliases may additionally name the node in-file (`&0192...` or a short anchor that equals the id).

Do not use serial integers, UUIDv4 as the **default ledger** key, or database-assigned ids that exist only after insert. Mint UUIDv7 in the writer (Python harness, designer, services) **before** persist.

## Ballot sheet U is random (not UUIDv7)

**Gotcha:** [UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-7) embeds a Unix timestamp. A printed or QR'd v7 would tell anyone who photographs the sheet **when it was minted** (and, roughly, when that voter was in the booth relative to others). That is a side channel. Ballot sheet identity is **[UUIDv4](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-4)** (random) when it is UUID-shaped.

- Minted `printed_code` / `U` = `ZTE.UuidV4`. Query `NextPrintedCode`. Layout refuses a UUID-shaped U whose version is 7.
- `ZTE.WireBallot.id` is also random (it is a ballot-shaped object). `ballot_id` is the printed U.
- Ledger facts, contests, options, voters, published definition rows stay UUIDv7.

Shorter human/scanner labels (`U-PREVIEW`) are still allowed for clerk preview. [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of a PNG names **bytes**, not an object row.

## Composite ballot id (optional checksum)

The two-part checksum is a **government optional**. Default **off**. Canaries still work without it: envelope slip, shuffle, scan, reveal image + `WireBallot` after commit. Ordinary voters still get ACK only.

When **on**, public canary lookup must **not** work from the paper alone. If it did, a booth selfie of the unique code would be a receipt. The verify key has **two parts**:

1. **Paper unique `U`.** Printed in registration marks. Scanners read it. Every sheet has one. You can photograph it. It identifies the physical sheet to the cameras and to `ZTE.WireBallot` as `printed_code`. Minted `U` is **random UUIDv4**, never UUIDv7. It is **not** enough to run the public checksum.
2. **Envelope secret `E`.** A high-entropy value on the canary **slip** (not a literal one bit: one bit only doubles a brute-force search). Ordinary voters never receive `E`. The hourly envelope is a stack of `E`s. Taking a slip is taking one `E`.

**Verify id** (what you plug into the checksum or the public canary page):

`checksum_id = SHA-256(E || U)` (domain-separated; lowercase hex). Structured JSON may carry both halves only on the **canary reveal** path, never in ordinary `PersonalStatus`.

Without `E`, `U` plus a photo of marks proves you marked a piece of paper. It does **not** prove that sheet is row *k* in the published digital set. A vote buyer who wants "counted as X" needs `checksum_id`, which needs both halves.

Without `U`, a stolen or leftover slip `E` is an unusable half. Staff void unused `E`s at hour end (they do not carry over).

**Ordinary public images** must not make `U` a self-serve index into a marks table. Canonical ordinary publication is filled bubbles plus substitution metadata, not "search by printed code, here is that voter's contest." Canary pages after reveal are keyed by `checksum_id`.

Internal sheet identity **is** `U` (random). Do not mint a second UUIDv7 “behind” the printed code. Do not put UUIDv7 in the QR: signing a v7 still prints the timestamp. The QR on an **issued** sheet is `{U}/p{page}.{sig}` (Ed25519 over `U`, page, style, geometry). The ledger row `ZTE.IssuedSheet` has a UUIDv7 fact id. `envelope_secret` is `E` and is permissioned until reveal. The checksum is a derived id, class `ZTE.ChecksumId`.

## Sources

- IETF RFC 9562, UUIDv7: <https://www.rfc-editor.org/rfc/rfc9562.html>
- NIST FIPS 180-4, SHA-256: [DOI](https://doi.org/10.6028/NIST.FIPS.180-4)
- Catalog: [REFERENCES.md](../sources/REFERENCES.md)
