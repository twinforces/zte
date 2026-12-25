# 19 — Wire ballot (mark / no-mark) and dual-scan

## Why

Pixels lie and cameras disagree on dust. On **election day**, **vote boxes** are the election. Two live scans agree when they produce the same `ZTE.WireBallot`: ballot style / sheet id plus a mark/no-mark bit per selection region. Broad agreement, not pixel identity.

**Qualification** (lab / known test ballots) is how a **scanner vendor** gets on the list. Live election day still agrees on vote boxes. Scanning and counting stay separate: any sheet-fed document scanner that meets the floor may image; counting is the independent triple, not firmware on the camera.

[Voluntary Voting System Guidelines (VVSG) 2.0](https://www.eac.gov/sites/default/files/TestingCertification/Voluntary_Voting_System_Guidelines_Version_2_0.pdf) does **not** name a dots-per-inch (DPI) floor. It requires published mark-detection thresholds ([1.1.6-G](https://www.eac.gov/sites/default/files/TestingCertification/Voluntary_Voting_System_Guidelines_Version_2_0.pdf)) and detection of a 1 mm centered #2-pencil line ([1.1.6-H](https://www.eac.gov/sites/default/files/TestingCertification/Voluntary_Voting_System_Guidelines_Version_2_0.pdf)). National Institute of Standards and Technology (NIST) optical-scan mark research used **300 dpi** as working quality; 100–150 dpi recount archives are too coarse for fill-fraction knobs. ZTE **decrees 300 dpi optical** (not interpolated upscale) as the vendor minimum.[^vvsg][^nist300]

### Vendor qualification floor (starting point)

1. **Resolution:** ≥ 300 dpi optical, letter or legal ballot stock, lossless PNG. JPEG is not a qualification format.
2. **Fiducials:** locate both registration marks (square upper-left, circle lower-right) or **reject**. After warp to the ballot-definition grid:
   - Fiducial centroid residual ≤ **2 px at 300 dpi** (≈ 0.17 mm).
   - Each selection-region rectangle residual ≤ **1 px** vs the published layout.
3. **Published black/white** (or grayscale-to-binary) threshold. Not proprietary.
4. **VVSG 1.1.6-H:** detect the 1 mm centered #2-pencil line across the target.[^vvsg]
5. **Dual-scan on known test sheets:** identical `ZTE.WireBallot`.
6. **Stretch pixel-grid** (qualification only): after warp, interiors of known black and white patches agree within a **1-pixel** morphological opening. A 4-pixel fuzz is too loose (it missed every `f` becoming an `fl` ligature). Pixel match is still **not sufficient**; include a **semantic glyph** fixture (`f` vs `fl`, known printed strings).

These numbers are the starting vendor bar. A jurisdiction may tighten them as a published 3-of-5 knob. They are not the live dual-scan contract.

This `WireBallot` language is also the counter test suite. The ballot subsystem can **draw a PNG for every wire-ballot variant** so independent counters prove they read boxes the same way.

## Wire type

`ZTE.WireBallot`:

- `id`: random UUIDv4 (ballot-shaped object; not a time-ordered ledger v7)
- `ballot_id` (printed sheet `U`; minted as random UUIDv4, never UUIDv7)
- `marks[]`: `{ option_id, state }` where `state` is `mark` or `no_mark`

No contest totals. No voter id on ordinary ballots. Canary/test wrappers may add `ZTE.OracleLink` after reveal.

Dual-scan path: each scanner PNG -> fill fraction per box -> apply **knobs** (default 10% threshold; vote-for-1 uses most-filled box; tie epsilon is **half the threshold**) -> `WireBallot`. Agreement compares the two wire ballots, not the percentages. Equal -> commit both PNG [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4)s plus the agreed wire ballot. Unequal -> EEL, no commit. See [21-governance-knobs.md](21-governance-knobs.md).

SHA-256 still names the **files**. Agreement names the **marks**.

## Canonical images

The same wire ballot is what the cleaner renders, **on the cached style page**, not as a crop of the scan: filled bubbles for `mark`, empty for `no_mark`, write-in crops blank, **no** overlay `U`/QR. `scrub_from_wire` / `occupancy_book_png` in `layout.py`. That PNG is the public ordinary image. Same marks yield the same bytes. Original camera PNG stays permissioned. The style we cache for print is the same raster we stamp occupancy onto for publication.

## Exhaustive image suite

For each ballot style, the designer knows the selection regions. The subsystem enumerates mark/no-mark assignments (legal under contest rules **and** illegal over/under-votes as expected-fail fixtures) and emits:

- `ZTE.WireBallot`
- canonical PNG
- SHA-256 of that PNG

Counters must match the wire ballot for every fixture. If a style has too many boxes for a naive `2^n` in one job, shard by contest; do not skip a region. Write-in regions are boxes too (`mark` means "write-in occupied"; the text itself is not on the public wire ballot). Handwriting is a `ZTE.WriteInBox` crop for later humans; counters do not read it.

**Kitchen camera set** is a different pile: the 12 printed sheets (10 issued + poison pack) scanned twice on the platen live in `tests/harness/kitchen/`. Those are Epson bytes, mixed sharpie, stray, and forged QR. Occupancy fixtures stay synthetic filled bubbles. Ingest: `python3 scripts/ten_ballot.py ingest`. [TEN_BALLOT.md](../demo/TEN_BALLOT.md).

## Sources

[^vvsg]: U.S. Election Assistance Commission, [*Voluntary Voting System Guidelines Version 2.0*](https://www.eac.gov/sites/default/files/TestingCertification/Voluntary_Voting_System_Guidelines_Version_2_0.pdf) (Feb. 10, 2021), requirements 1.1.6-G (published mark-detection thresholds) and 1.1.6-H (1 mm centered #2-pencil line). Landing page: <https://www.eac.gov/voting-equipment/voluntary-voting-system-guidelines>.

[^nist300]: Trachtenberg, [*Development of Appropriate Test Markings for Optical Scan Voting Machines, Phase 1*](https://www.nist.gov/publications/development-appropriate-test-markings-optical-scan-voting-machines-phase-1-ballot) (NIST contract SB1341-10-SE-0745, May 2011), 300 dpi working scans; [PDF](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=907866). Related: NIST IR 8069, [*Systematic Measurement of Marginal Mark Types on Voting Ballots*](https://doi.org/10.6028/NIST.IR.8069) (2015). Catalog: [REFERENCES.md](../sources/REFERENCES.md).
