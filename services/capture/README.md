# Capture service

**Why:** Dual ImagingDriver cameras, image commitments, stray-mark derived images as new objects. Scanning is not counting.

This slice:

- `EsclImagingDriver` — Mopria eSCL / Apple AirScan. Pull a page, store PNG. Set `ZTE_ESCL_URL` (Epson ET-2750 on this LAN answered at `https://<printer>/eSCL`). `ZTE_ESCL_INSECURE=1` (default) skips a self-signed device cert. Do not call vendor tally URLs.
- `LabHopperImagingDriver` — permute PNG files, then emit them as `ZTE.ImageCapture`. Test stand-in for a person shuffling paper into the ADF. Not the precinct hopper. Not the count-time virtual shuffler.
- CQRS: `LoadLabHopper`, `ShuffleLabHopper`, `ScanNext`, `RecordImageCapture`, `CommitImagePair`, queries `ListCaptures`, `ScannerCapabilities`, `ImageSet`. PUT `/objects` is PNG ingest (not a second dialect).
- Dual-scan: `wire_read.png_to_wire` (oval fill vs empty style page). Agreement is mark/no-mark bits. Query `ImageSet` lists commitments, disagreements, `stray_marks`, `duplicate_sheets`, and `bad_signatures`. `PairScanPasses` matches two lists by QR `U` (shuffle between platen passes).
- Stray: `stray.detect_stray` vs empty style, ovals/write-in/QR allowed. Floor 144 px. Event, not crop, not 409. `CommitImagePair` also stores `scrub_from_wire` so the public PNG has occupancy only; the camera PNG keeps the margin ink.
- Poison: `qr_auth` — stuffed duplicate `U`, forged issue signature. Pass `issue_public_key_hex`. Event, not 409.

The Epson ET-2750 on the lab LAN is **platen** AirScan (JPEG/PDF, no PNG, no ADF). One sheet on the glass, then `ScanNext`. Hands still shuffle. JPEG is stored as PNG.

Run: `ZTE_ESCL_URL=https://192.168.7.43 uvicorn app:app --app-dir services/capture --port 8001`.

Orientation: `orient.canonicalize_png` (square UL, two-point fiducials, then style-page text correlation + ECC). Pass the ballot book so the cached style is the template. Public publication and explicit `RecordImageSubstitution` HTTP still later.
