# Kitchen-table ten-ballot test

**Why:** One pass should exercise print, hand marks at mixed fill, scan, shuffle, and a second scan with the sheet the wrong way. Pair by the QR `U`, not by stack order. The Epson ET-2750 is a **platen**: one sheet on the glass at a time.

This is not a live election. Paper is still ground truth. Software only records images and whether the two passes agree on boxes.

## What you do

1. Stand up an election definition (or the demo seed) and **print ten issued sheets**.
2. Mark them with a sharpie. Mix it: empty, light tick, heavy fill, X, scribble **in the oval**, and at least **one stray mark outside** ovals and write-in crops (margin scribble). Write-in crop ink is a write-in, not a stray.
3. Scan pass A: each sheet **right way up** (square fiducial upper-left).
4. Shuffle the ten by hand.
5. Scan pass B: each sheet **the wrong way** (upside down on the glass is the main case).
6. Pair the two passes. Order must not matter. Same `U` must agree on mark/no-mark.

## What software must do

- Issue ten unique `U`s and AirPrint each letter PDF.
- Canonicalize each scan from the square/circle fiducials (180° is a first-class path).
- Read `U` from the QR, not from a typed field.
- `PairScanPasses` matches pass A to pass B by `U`.
- Dual-scan commits boxes, not pixels. Light sharpie vs heavy sharpie on the same oval should still be `mark` at the 10% fill knob.
- Ink outside ovals, write-in crops, and the QR strip is `ZTE.StrayMarkEvent`. Sensor dust below ~1 mm² is ignored. Stray does **not** 409 the pair; the boxes still commit. Mulligan is a government decision.

## Commands

Registration (`ZTE_PRINT=cups` to spool):

```
POST /commands/PrintIssuedBatch
{ "meta": { "actor_key_id": "gov", ... }, "body": { "count": 10, "precinct_id": "p1", "printer_id": "EPSON_ET_2750_Series" } }
```

Capture (`ZTE_ESCL_URL=https://192.168.7.43`): ten times `ScanNext` `source=escl` for pass A, ten times for pass B, then `PairScanPasses` with the two SHA lists and the published `book`.

Helper: `python3 scripts/ten_ballot.py print` (issues and prints; does not mark or scan for you).
