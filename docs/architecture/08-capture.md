# 08 — Capture

## Why

A scanner that tallies is an unauditable computer. ZTE scanners are cameras with clocks.

## Flow

1. **Physical** shuffler mixes ordinary, canary, and test paper (not implemented in software). [26-shufflers.md](26-shufflers.md).
2. Two image-only scanners emit `ZTE.ImageCapture` (PNG, device id, UTC timestamp).
3. Each PNG is identified by **SHA-256 of its file bytes**. Dual-scan agreement is **not** those hashes and **not** pixels.
4. Each scan is reduced to `ZTE.WireBallot` (ballot id + Mark/No-Mark per vote box). Agreement service compares the two wire ballots. Mismatch -> EEL event, no commit.
5. Commitment publisher writes `ZTE.ImageCommitment` (`png_sha256`) to ledger and public bulletin board **before** any image publication.
6. Stray marks: if ink exists outside ballot-definition selection regions, **none are allowed**. That is detection (EEL, possible mulligan), not a crop.
7. Cleaning (ordinary ballots): render the agreed `ZTE.WireBallot` as a canonical filled-bubble PNG. Original marked PNG is **never deleted** and is **not public**. Record `ZTE.ImageSubstitution`. Auditors retrieve both and verify the substitution.
8. Public publication: canonical ordinary images + substitution records; **full** canary and test images.

Scanners never receive "this sheet is a test" in band.
