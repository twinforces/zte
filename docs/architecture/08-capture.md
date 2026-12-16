# 08 — Capture

## Why

A scanner that tallies is an unauditable computer. ZTE scanners are cameras with clocks. **Scanning and counting are separate.** Any sheet-fed document scanner that meets the qualification floor ([19-wire-ballot.md](19-wire-ballot.md)) may image. Counting is the independent triple, not firmware on the device.

## Flow

1. **Physical** shuffler mixes ordinary, canary, and test paper (hands into the ADF). Lab tests use a PNG hopper that permutes feed order. Neither is the counting-slice virtual shuffler. [26-shufflers.md](26-shufflers.md).
2. Two image-only scanners emit `ZTE.ImageCapture` (PNG, device id, UTC timestamp). Kitchen-table dual-scan may be **one camera, two passes** (mark, scan, shuffle, scan the other way). Pair by QR `U`, not by hopper order.
3. Each PNG is identified by **[SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of its file bytes**. Dual-scan agreement is **not** those hashes and **not** pixels.
4. Each scan is reduced to `ZTE.WireBallot` (ballot id + Mark/No-Mark per vote box). Agreement service compares the two wire ballots. Mismatch -> EEL event, no commit.
5. Commitment publisher writes `ZTE.ImageCommitment` (`png_sha256`) to ledger and public bulletin board **before** any image publication.
6. Stray marks: if ink exists outside ballot-definition selection regions, **none are allowed**. That is detection (EEL, possible mulligan), not a crop. Compare each scan to the empty style page with ovals, write-in crops, and the QR strip masked. Extra ink below `STRAY_MIN_PIXELS` (144, ~1 mm² at 300 dpi) is dust, not an event. A stray does **not** fail dual-scan; `CommitImagePair` still commits boxes and lists `ZTE.StrayMarkEvent` on the response and on `ImageSet`.
6b. Poison paper: a second sheet with an already-committed `U` is `ZTE.DuplicateSheetEvent`. A QR that does not verify under `BallotIssuePublicKey` is `ZTE.BadSheetSignature`. Pass `issue_public_key_hex` on `CommitImagePair` / `PairScanPasses`. Still commit boxes. Lab print is `PrintPoisonBatch` (`poison.poison_pack`); it does **not** mint `issued_sheets`.
7. Cleaning (ordinary ballots): **do not crop the camera PNG**. Take the published style page (already cached for print), overlay that sheet’s `U`/QR, and fill ovals from the agreed `ZTE.WireBallot`. That is `scrub_from_wire`. Original marked PNG is **never deleted** and is **not public**. Record `ZTE.ImageSubstitution` (includes `style_page_sha256`). Auditors retrieve original + cleaned + paper and verify the substitution.
8. Public publication: canonical ordinary images + substitution records; **full** canary and test images.

Scanners never receive "this sheet is a test" in band.

## Network ingest

First live `ImagingDriver` is **[eSCL](https://mopria.org/mopria-escl-specification)** (Mopria; Apple **AirScan**): HTTP to a sheet-fed scanner, pull PNG (JPEG is transcoded to PNG), stamp `device_id` + UTC. Set `ZTE_ESCL_URL` (example `http://printer.local/eSCL`). Device tickets are XML; CQRS stays JSON. Also acceptable: [TWAIN Direct](https://twaindirect.org/) (HTTPS JSON) or IPP Scan ([PWG 5100.17](https://ftp.pwg.org/pub/pwg/candidates/cs-ippscan10-20140918-5100.17.pdf)). Classic TWAIN/ISIS/WIA stay USB/local adapters behind the same port.

Slice: `services/capture/` (`EsclImagingDriver`, `LabHopperImagingDriver`, `wire_read.png_to_wire`, `stray.detect_stray`, `qr_auth`). Commands `ScanNext`, `RecordImageCapture`, `CommitImagePair`. Dual-scan compares two `ZTE.WireBallot`s (fill vs empty style oval, default 10%, vote-for-1 argmax, tie epsilon half threshold). Dust outside boxes is not a mismatch. Disagree → `ZTE.ScanDisagreement`, no commitment. Stray ink outside selection regions → `ZTE.StrayMarkEvent`, still commit. Duplicate `U` and bad issue signatures are events on `ImageSet`. Sheet `U` is read from the QR on each PNG (`qr_read.py`, OpenCV). Cameras that disagree on `U` mismatch. Platen scans are rotated onto the grid from the square/circle fiducials (`orient.canonicalize_png`) so a sheet placed backwards is still the same ballot. Fine affine warp of a skewed photo and `RecordImageSubstitution` HTTP still wait.

None of these protocols return contest totals. If a vendor box adds a tally endpoint, do not call it. See [ImagingDriver.md](../contracts/drivers/ImagingDriver.md).

## Precinct close (door vs paper vs processed)

The three-way audit is **physical vs electronic reality**, not contest totals from a scanner:

1. Bodies through the door: check-ins / ballots issued.
2. Physical paper ballots in the hopper or sealed container.
3. Count of **sheets processed** (committed image sets / agreed wire ballots).

Example failure from last election: "1000 people came through the door, the machine reported 1005 votes." That mismatch is the signal. Scanners must not emit contest totals that could be compared instead of sheet counts.

## Sources

- Mopria eSCL: <https://mopria.org/mopria-escl-specification>
- PWG 5100.17-2014 IPP Scan: [PDF](https://ftp.pwg.org/pub/pwg/candidates/cs-ippscan10-20140918-5100.17.pdf), [index](https://www.pwg.org/standards.html)
- TWAIN Direct: <https://twaindirect.org/>
- SHA-256: [FIPS 180-4](https://doi.org/10.6028/NIST.FIPS.180-4)
- Catalog: [REFERENCES.md](../sources/REFERENCES.md)
