# 08 — Capture

## Why

A scanner that tallies is an unauditable computer. ZTE scanners are cameras with clocks. **Scanning and counting are separate.** Any sheet-fed document scanner that meets the qualification floor ([19-wire-ballot.md](19-wire-ballot.md)) may image. Counting is the independent triple, not firmware on the device.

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

## Network ingest (later; not registration)

When we implement capture, prefer **eSCL** (Mopria; Apple **AirScan**) as the first live `ImagingDriver`: HTTP to a sheet-fed scanner, pull PNG (or lossless, then store PNG), stamp `device_id` + UTC. Also acceptable: TWAIN Direct (HTTPS JSON) or IPP Scan (PWG 5100.17). Classic TWAIN/ISIS/WIA stay USB/local adapters behind the same port.

None of these protocols return contest totals. If a vendor box adds a tally endpoint, do not call it. See [ImagingDriver.md](../contracts/drivers/ImagingDriver.md).

## Precinct close (door vs paper vs processed)

The three-way audit is **physical vs electronic reality**, not contest totals from a scanner:

1. Bodies through the door: check-ins / ballots issued.
2. Physical paper ballots in the hopper or sealed container.
3. Count of **sheets processed** (committed image sets / agreed wire ballots).

Example failure from last election: "1000 people came through the door, the machine reported 1005 votes." That mismatch is the signal. Scanners must not emit contest totals that could be compared instead of sheet counts.
