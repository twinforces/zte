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

## Composite ballot id (canary `C` + paper `U`)

Canary lookup is always two parts. Ordinary voters still get ACK only. Public canary lookup must **not** work from the paper alone. If it did, a booth selfie of the unique code would be a receipt. The verify key:

1. **Paper unique `U`.** Printed in registration marks. Scanners read it. Every sheet has one. You can photograph it. It identifies the physical sheet to the cameras and to `ZTE.WireBallot` as `printed_code`. Minted `U` is **random UUIDv4**, never UUIDv7. It is **not** enough to open the public canary page.
2. **Envelope secret `E` (coupon `C`).** A high-entropy value on the canary **slip** as **one QR** (not a literal one bit: one bit only doubles a brute-force search). Ordinary voters never receive `C`. The hourly envelope is a stack of those QRs. Taking a slip is taking one `C`. The ballot QR is still `{U}/p{page}.{sig}`; do not print `C` on the sheet.

**Verify id** (what you plug into the checksum or the public canary page):

`checksum_id = SHA-256(C || U)` (domain-separated; lowercase hex; `C` is `E`). The precinct claim stores that same hash as the **bind** and does not store `U`. Reveal submits `C` and `U`; a second sheet with the same `C` fails. Structured JSON may carry both halves only on the **canary reveal** path, never in ordinary `PersonalStatus`.

Without `C`, `U` plus a photo of marks proves you marked a piece of paper. It does **not** prove that sheet is row *k* in the published digital set. A vote buyer who wants "counted as X" needs `checksum_id`, which needs both halves.

Without `U`, a stolen or leftover slip `C` is an unusable half. Staff void unused slips at hour end (they do not carry over).

**Ordinary public images** must not make `U` a self-serve index into a marks table. Canonical ordinary publication is filled bubbles on the style page **with no QR and no `U` note**, plus substitution metadata. If the raster still has the QR, a phone scan is the index. Canary pages after reveal are keyed by `checksum_id` (`C||U`), not by grepping the gallery. Identified test ballots are retired.

**Do not put the in-person join on the ledger.** `IssueBallotSheet` mints a random `U` and records precinct, style, payloads — not `person_id`. A blockchain cannot enforce a read throttle: every peer already has every fact. Same reason canary rate is a physical envelope, not chaincode coupons. Mail already binds person and paper on the envelope. Capture's `RecordBallotIssued` is a **working-set** pair for close and absentee override; it must not become `ZTE.IssuedSheet`. HTTP `VoterSheetJoin` is console-shopping detection (`join_throttle_per_hour`, start 8 → 429 and `ZTE.JoinThrottleEvent`). `ImageSet` has no `person_id`. Copying the capture pad is IRL custody.

Internal sheet identity **is** `U` (random). Do not mint a second UUIDv7 “behind” the printed code. Do not put UUIDv7 in the QR: signing a v7 still prints the timestamp. The QR on an **issued** sheet is `{U}/p{page}.{sig}` (Ed25519 over `U`, page, style, geometry). The ledger row `ZTE.IssuedSheet` has a UUIDv7 fact id. `envelope_secret` is `E` and is permissioned until reveal. The checksum is a derived id, class `ZTE.ChecksumId`.

## Sources

- IETF RFC 9562, UUIDv7: <https://www.rfc-editor.org/rfc/rfc9562.html>
- NIST FIPS 180-4, SHA-256: [DOI](https://doi.org/10.6028/NIST.FIPS.180-4)
- Catalog: [REFERENCES.md](../sources/REFERENCES.md)
