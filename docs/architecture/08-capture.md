# 08 — Capture

## Why

Stage map: [33](33-stages.md). Sequence: [05-dual-scan-commit-publish.mmd](../sequences/05-dual-scan-commit-publish.mmd). **Gate** and other tokens: [glossary](../GLOSSARY.md).

A scanner that tallies is an unauditable computer. ZTE scanners are cameras with clocks. **Scanning and counting are separate.** Any sheet-fed document scanner that meets the qualification floor ([19-wire-ballot.md](19-wire-ballot.md)) may image. Counting is the independent triple, not firmware on the device.

## Flow

1. **Physical** shuffler mixes ordinary, canary, and test paper (hands, or a **6–12 bin collator**: random \(k \in 2..n\) riffles, then the ADF or platen). Lab tests use a PNG hopper that permutes feed order. Neither is the counting-slice virtual shuffler. [26-shufflers.md](26-shufflers.md).
2. Two image-only scanners emit `ZTE.ImageCapture` (PNG, device id, UTC timestamp). Kitchen-table dual-scan may be **one camera, two passes** (mark, scan, shuffle, scan the other way). Pair by QR `U`, not by hopper order.
3. Each PNG is identified by **[SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of its file bytes**. Dual-scan agreement is **not** those hashes and **not** pixels.
4. Each scan is reduced to `ZTE.WireBallot` (ballot id + Mark/No-Mark per vote box) as a **gate**. Agreement service compares the two wires. Mismatch -> EEL event, no commit. That wire is not `OccupancyWires`.
5. Commitment publisher writes `ZTE.ImageCommitment` (`png_sha256`) to ledger and public bulletin board **before** any image publication. Live capture also notes `U` on registration (`NoteImageCommitment`) so a canary cannot reveal until the pair committed.
6. Stray marks: if ink exists outside ballot-definition selection regions, **none are allowed**. That is detection (EEL, possible mulligan), not a crop. After canonicalize, extra ink is **dark scan pixels that are not dilated style ink** and not in an oval / write-in / QR. A 3 px dilate of the empty style swallows platen residual of printed glyphs and rules; it does not swallow “Hello” in the margin. Extra below `STRAY_MIN_PIXELS` (144, ~1 mm² at 300 dpi) is dust, not an event. A stray does **not** fail dual-scan; `CommitImagePair` still commits boxes and lists `ZTE.StrayMarkEvent` on the response and on `ImageSet`. `GET /queries/StrayMarkEvent` reads it.
6b. Poison paper: a second sheet with an already-committed `U` is `ZTE.DuplicateSheetEvent`. A QR that does not verify under `BallotIssuePublicKey` is `ZTE.BadSheetSignature`. Pass `issue_public_key_hex` on `CommitImagePair` / `PairScanPasses`. Still commit boxes. Lab print is `PrintPoisonBatch` (`poison.poison_pack`); it does **not** mint `issued_sheets`.
7. Cleaning (ordinary ballots, **including stray-mark sheets**): **do not crop or scribble the camera PNG**. Read `U` from the QR after `canonicalize_png`. On a successful `CommitImagePair`, `canonicalize_then_strip` stores a **new** object (oriented camera, overlay gone) and records `ZTE.ImageSubstitution`. Dual-scan was only the gate. Counters read that stripped raster and **emit** `WireBallot`. Occupancy paint from a wire is the qualification fixture suite, not this hop. Original marked PNG is **never deleted** and is **not public**. A generic eSCL scanner is still a ballot box: it saw the pair.
8. Public publication: stripped ordinary rasters + substitution records. Canaries stay willing-linkable after `C||U` reveal (`CanaryPage` keyed by `checksum_id`). Identified test ballots are retired.

Scanners never receive "this sheet is a test" in band.

## Network ingest

First live `ImagingDriver` is **[eSCL](https://mopria.org/mopria-escl-specification)** (Mopria; Apple **AirScan**): HTTP to a sheet-fed scanner, pull PNG (JPEG is transcoded to PNG), stamp `device_id` + UTC. Set `ZTE_ESCL_URL` (example `http://printer.local/eSCL`). Device tickets are XML; CQRS stays JSON. **The map is not the territory, and the device is not the ICD:** code against what the box does (HTTP `Location` on HTTPS, `NextDocument` 503, DELETE the job after the page, platen JPEG), not against a clean reading of Mopria. Also acceptable: [TWAIN Direct](https://twaindirect.org/) (HTTPS JSON, `TwainDirectImagingDriver`, `ZTE_TWAIN_URL`) or IPP Scan ([PWG 5100.17](https://ftp.pwg.org/pub/pwg/candidates/cs-ippscan10-20140918-5100.17.pdf), `IppScanImagingDriver`, `ZTE_IPP_SCAN_URL`). Classic TWAIN/ISIS/WIA stay USB/local adapters behind the same port.

Load-bearing CQRS HTTP (PNG store, lab hopper, ScanNext, door logs, `CommitImagePair` on supplied `wire_a`/`wire_b`, `PublishImages`, public cleaned objects) is Go and Rust (`services/capture/http-go/`, `http-rust/`). Python FastAPI (`app.py`) is the original prototype and pytest host. Pixel dual-scan / eSCL stay on that prototype. `pytest tests/harness/test_capture_http_native.py`.

Slice: `services/capture/` (`EsclImagingDriver`, `LabHopperImagingDriver`, `wire_read.png_to_wire`, `stray.detect_stray`, `qr_auth`, `canonicalize_then_strip` on commit). Commands `ScanNext`, `RecordImageCapture`, `CommitImagePair`. Dual-scan compares two `ZTE.WireBallot`s (fill vs empty style oval, default 10%, vote-for-1 argmax, tie epsilon half threshold). Dust outside boxes is not a mismatch. Disagree → `ZTE.ScanDisagreement`, no occupancy wire from the cameras. Scanners still persist the PNGs. Uncountable is a **counter** that cannot commit, not a camera reject. Torn/damaged/blank stock is a clerk `RecordUncountableSheet`. `GET /queries/ScanDisagreement` reads it. Stray ink outside selection regions → `ZTE.StrayMarkEvent`, still commit; the published raster is oriented camera with overlay stripped. Duplicate `U` and bad issue signatures are events on `ImageSet`. Sheet `U` is read from the QR on each PNG (`qr_read.py`, OpenCV). Cameras that disagree on `U` mismatch. Platen scans are rotated onto the grid from the square/circle fiducials (`orient.canonicalize_png`) so a sheet placed backwards is still the same ballot, then a two-point similarity (UL square / LR circle centroids → published centers) pins oval boxes when the platen sheet is shifted or a few degrees off. The published style raster is the rest of the registration field: after the two fiducials, `orient._register_style` matches **oval strokes** (and rules / write-in outlines) against `cached_style_page`, then ECC. Interiors stay off so a filled bubble does not pull the warp. Extra dedicated marks are optional on a later style; kitchen sheets keep the two they have. `PublishImages` puts `ZTE.PublishedImageSet` on `BulletinBoardDriver`. `GET /queries/PublishedImageSet` reads it. Public GET `/public/objects/{sha}` is cleaned only. `RecordImageSubstitution` HTTP is explicit and idempotent; commit already writes the substitution.

None of these protocols return contest totals. If a vendor box adds a tally endpoint, do not call it. See [ImagingDriver.md](../contracts/drivers/ImagingDriver.md). They also do not speak GELF. Ops errors are capture `LogDriver` (5xx, disagreement), not a camera firmware catalog.

## Precinct close (door vs paper vs processed)

The three-way audit is **physical vs electronic reality**, not contest totals from a scanner. How ES&S/Hart/Dominion and the EAC already account for stock, spoils, and poll books — and which part ZTE refuses — is [29-ballot-reconciliation.md](29-ballot-reconciliation.md).

1. Bodies through the door: unique check-ins.
2. Physical paper ballots in the hopper or sealed container.
3. Count of **sheets processed** (committed image sets / agreed wire ballots, unique `U`).

**1 person = 1 successful vote.** The public count is persons with one counted commitment. Spoils, voids, walk-aways, and held provisionals are **logs** (`RecordSheetVoid`, `RecordWalkaway`, `RecordProvisionalHeld`). They do not add a vote. A spoil-then-replacement is still one person. Extra committed `U`s without extra people are stuffing. **In-person overrides mail:** `RecordMailReceived` / `RecordMailCounted` are not door check-in; a later precinct `U` for that `person_id` supersedes the mail `U` (`ReconcileAbsentee`, night totals get a public delta). Same printed `U` twice is still `DuplicateSheetEvent`. Query `PrecinctClose` and `AbsenteeReconciliation`. `PrecinctClose` includes ERR `BallotCounts` (canvass buckets from door facts). [29-ballot-reconciliation.md](29-ballot-reconciliation.md). The voter→`U` pair lives on the capture pad for close and absentee override. It is **not** `ZTE.IssuedSheet`. `ImageSet` is `U`→scan without the person. HTTP `VoterSheetJoin` is a throttled console of that pad, not a ledger query. Mail already printed the join on the envelope.

Example failure from last election: "1000 people came through the door, the machine reported 1005 votes." That mismatch is the signal. Scanners must not emit contest totals that could be compared instead of people and sheets.

## Sources

- Ballot accounting: [29-ballot-reconciliation.md](29-ballot-reconciliation.md)
- Mopria eSCL: <https://mopria.org/mopria-escl-specification>
- PWG 5100.17-2014 IPP Scan: [PDF](https://ftp.pwg.org/pub/pwg/candidates/cs-ippscan10-20140918-5100.17.pdf), [index](https://www.pwg.org/standards.html)
- TWAIN Direct: <https://twaindirect.org/>
- SHA-256: [FIPS 180-4](https://doi.org/10.6028/NIST.FIPS.180-4)
- Catalog: [REFERENCES.md](../sources/REFERENCES.md)
