# Kitchen-table ten-ballot test

**Why:** One pass should exercise print, hand marks at mixed fill, scan, shuffle, and a second scan with the sheet the wrong way. Pair by the QR `U`, not by stack order. The Epson ET-2750 is a **platen**: one sheet on the glass at a time.

This is not a live election. Paper is still ground truth. Software only records images and whether the two passes agree on boxes.

## What you do

1. Stand up an election definition (or the demo seed) and **print ten issued sheets**.
2. Print a **poison pack** too: one extra sheet that clones an issued `U`, and one whose QR is signed with the wrong key. Mix those into the pile. They are lab paper, not inventory.
3. Mark them with a sharpie. Mix it: empty, light tick, heavy fill, X, scribble **in the oval**, and at least **one stray mark outside** ovals and write-in crops (margin scribble). Write-in crop ink is a write-in, not a stray.
4. Scan pass A: each sheet **right way up** (square fiducial upper-left). Include the poison sheets.
5. Shuffle the pile by hand.
6. Scan pass B: each sheet **the wrong way** (upside down on the glass is the main case).
7. Pair the two passes. Order must not matter. Same `U` must agree on mark/no-mark. The cloned `U` is `ZTE.DuplicateSheetEvent`. The forged QR is `ZTE.BadSheetSignature`. Boxes can still commit.

## What software must do

- Issue ten unique `U`s and AirPrint each letter PDF.
- Canonicalize each scan from the square/circle fiducials (180° is a first-class path).
- Read `U` from the QR, not from a typed field.
- `PairScanPasses` matches pass A to pass B by `U`.
- Dual-scan commits boxes, not pixels. Light sharpie vs heavy sharpie on the same oval should still be `mark` at the 10% fill knob.
- Ink outside ovals, write-in crops, and the QR strip is `ZTE.StrayMarkEvent`. Sensor dust below ~1 mm² is ignored. Stray does **not** 409 the pair; the boxes still commit. Mulligan is a government decision.
- Poison pack (`PrintPoisonBatch`): duplicate issued `U` and a bad issue signature. One command, not a pile of one-off atoms. Capture shouts; it does not mint those sheets.

## Commands

Registration (`ZTE_PRINT=cups` to spool):

```
POST /commands/PrintIssuedBatch
{ "meta": { "actor_key_id": "gov", ... }, "body": { "count": 10, "precinct_id": "p1", "printer_id": "EPSON_ET_2750_Series" } }

POST /commands/PrintPoisonBatch
{ "meta": { "actor_key_id": "gov", ... }, "body": { "precinct_id": "p1", "printer_id": "EPSON_ET_2750_Series" } }
```

Capture (`ZTE_ESCL_URL=https://192.168.7.43`): **twelve** times `ScanNext` `source=escl` for pass A (10 issued + 2 poison), twelve times for pass B, then `PairScanPasses` with the two SHA lists and the published `book`.

Helper: `python3 scripts/ten_ballot.py print` then `python3 scripts/ten_ballot.py poison` (does not mark or scan for you). Pass `issue_public_key_hex` from `BallotIssuePublicKey` when pairing so forged QRs are visible.

After both passes: `python3 scripts/ten_ballot.py ingest` writes the camera PNGs into `tests/harness/kitchen/` (capture test set). That is **not** the occupancy fixture suite (`wire_fixtures`). Those 24 images (12 sheets × 2 passes) are the kitchen regression set.
