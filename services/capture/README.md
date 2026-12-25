# Capture service

**Why:** Dual ImagingDriver cameras, image commitments, stray-mark derived images as new objects. Scanning is not counting.

Load-bearing CQRS HTTP (PNG ingest, lab hopper, door logs) is Go / Rust (`http-go/`, `http-rust/`). Python stays the harness, including eSCL and dual-scan.

This slice:

- `EsclImagingDriver` — Mopria eSCL / Apple AirScan. Pull a page, store PNG. Set `ZTE_ESCL_URL` (Epson ET-2750 on this LAN answered at `https://<printer>/eSCL`). `ZTE_ESCL_INSECURE=1` (default) skips a self-signed device cert. Do not call vendor tally URLs.
- `TwainDirectImagingDriver` — TWAIN Direct session JSON over HTTPS. Pull a page, store PNG. Set `ZTE_TWAIN_URL`. Device JSON is not CQRS. Pytest never needs a box.
- `IppScanImagingDriver` — PWG 5100.17 IPP Scan. Pull a page, store PNG. Set `ZTE_IPP_SCAN_URL`. Device `application/ipp` is not CQRS. Pytest never needs a box.
- `LabHopperImagingDriver` — permute PNG files, then emit them as `ZTE.ImageCapture`. Test stand-in for a person shuffling paper into the ADF. Not the precinct hopper. Not the count-time virtual shuffler.
- CQRS: `LoadLabHopper`, `ShuffleLabHopper`, `ScanNext`, `RecordImageCapture`, `CommitImagePair`, `RecordImageSubstitution`, `PublishImages`, close logs `RecordCheckIn` / `RecordBallotIssued` / `RecordWalkaway` / `RecordSheetVoid` / `RecordProvisionalHeld` / `RecordMailReceived` / envelope review (`RecordSignatureReview`, cure) / ballot review (`RecordBallotInterpretation`, `RecordVoterContact`, query `BallotReviewQueue`) / `RecordMailCounted` / `ReconcileAbsentee`, query `MailEnvelopeQueue`. Python prototype refuses count until the envelope is accepted. Native Go/Rust not gated yet. queries `ListCaptures`, `ScannerCapabilities`, `ImageSet`, `PublishedImageSet`, `ScanDisagreement`, `StrayMarkEvent`, `DuplicateSheetEvent`, `BadSheetSignature`, `ImageSubstitution`, `PrecinctClose`, `CardInventory`, `AdjudicationLog`, `VoterSheetJoin`, `JoinThrottleEvent`, `AbsenteeReconciliation`. PUT `/objects` is PNG ingest (not a second dialect). Successful `CommitImagePair` / `PairScanPasses` notes `U` on registration (`ZTE_REG`, same `NoteImageCommitment` as the lab command) so canary reveal is after a real pair. Tests inject `note_commitment`. A down registration does not 409 the cameras. In-person overrides mail; same `U` twice is still stuffing.
- Dual-scan: `wire_read.png_to_wire` (oval fill vs empty style page). Agreement is mark/no-mark bits. Query `ImageSet` lists commitments, disagreements, `stray_marks`, `duplicate_sheets`, and `bad_signatures`. `PairScanPasses` matches two lists by QR `U` (shuffle between platen passes).
- Stray: `stray.detect_stray` vs empty style, ovals/write-in/QR allowed. Floor 144 px. Event, not crop, not 409. `CommitImagePair` also stores `scrub_from_wire` so the public PNG has occupancy only; the camera PNG keeps the margin ink.
- Poison: `qr_auth` — stuffed duplicate `U`, forged issue signature. Pass `issue_public_key_hex`. Event, not 409.

The Epson ET-2750 on the lab LAN is **platen** AirScan (JPEG/PDF, no PNG, no ADF). One sheet on the glass, then `ScanNext`. Hands still shuffle. JPEG is stored as PNG.

Run: `ZTE_ESCL_URL=https://192.168.7.43 uvicorn app:app --app-dir services/capture --port 8001`. Canary note: `ZTE_REG=http://127.0.0.1:8000`.

Orientation: `orient.canonicalize_png` (square UL, two-point fiducials, then style-page text correlation + ECC). Pass the ballot book so the cached style is the template. Virtual election platen: `scan_issues.abuse_scan` skews −10..+10° and coin-flips 180°, then canonicalize. `--plumbing` posts `RecordCheckIn` / `RecordBallotIssued` then two-camera `CommitImagePair` of those recovered faces. `PublishImages` writes `ZTE.PublishedImageSet` on `BulletinBoardDriver` (Memory default). `GET /queries/PublishedImageSet` reads it. Public GET `/public/objects/{sha}` serves cleaned PNGs only. Camera originals stay on lab GET `/objects/{sha}`. `RecordImageSubstitution` is explicit and idempotent; commit already writes the substitution.
