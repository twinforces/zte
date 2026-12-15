# 08 — Capture

## Why

A scanner that tallies is an unauditable computer. ZTE scanners are cameras with clocks.

## Flow

1. Physical shuffler mixes ordinary, canary, and test paper.
2. Two image-only scanners emit `ZTE.ImageCapture` (PNG, device id, UTC timestamp).
3. Agreement service compares the pair (pixel or canonicalized PNG). Mismatch -> EEL event, no commit.
4. Commitment publisher writes `ZTE.ImageCommitment` (content hash) to ledger and public bulletin board **before** broad image publication.
5. Stray-mark detector may propose a canonical replacement image. Replacement is additional evidence, not deletion of the original PNG. Original remains in object storage.
6. Later publication: cleaned ordinary images (marks preserved, identifying stray PII stripped per policy) plus **full** canary and test images.

Scanners never receive "this sheet is a test" in band.
