# 07 — Ballot production

## Why

If the scanner or printer can tell test ballots from ordinary ones before shuffle, the test is theater. Just-in-time injection plus physical shuffle is the point.

## Designer

[NIST Ballot Definition](https://doi.org/10.6028/NIST.SP.1500-20) for geometry and registration marks. Standard grid. The designer **emits known image regions where selections may occur**. Counters and the cleaner only look there. Anything outside those rectangles is a stray mark; none are allowed.

Emoji sequences (`ZTE.EmojiSequence`) on the **ballot face** are the public identifier: **party slot, candidate slot, extra uniqueness slots**. The designer **rejects** lookalikes and collisions. [28-emoji-sequences.md](28-emoji-sequences.md). Separate from the canary in-band grid binding.

The designer **writes** a YAML forest: 2-space indent, aliases where a contest or box is shared (same node, not a copy). XML is not used. [20-yaml.md](20-yaml.md)

## List → layout

The face is a **function of the contest list**, not a page-design app. Input: contests, candidates, party emoji, `U` barcode payload, stock size. Output: [Ballot Definition](https://doi.org/10.6028/NIST.SP.1500-20) geometry plus `ZTE.SelectionRegion`s. Paint (300 dpi PNG, optional print PDF) reads those numbers. HTML is a **preview View** of the same numbers if we want one. Chromium is not the layout engine.

Slice: `services/ballot-production/layout.py` (`layout_ballot`, `paint_png`). Letter 300 dpi. QR of `U`. Square UL / circle LR fiducials. Candidates come from the spec list, **not** from registration.

Admin (same `/official` console): `DefineContest`, `DefineOption`, `SoftDeleteContest`, `SoftDeleteOption` are **government clerk** commands — one gov key, immediately live. Not 3-of-5 (that stays on the roll). Queries `ListContests`, `BallotFacePreview` still need an enrolled official. Clerk raster `GET /preview/ballot.png` (actor header) paints that definition beside the contest list. PNG preview is a human artifact, not a second CQRS dialect. Options are candidates **or** Yes/No on an initiative/proposition.

Default placement is a **standard grid**, same physical layout for every precinct (only text and emoji sequences change). No butterfly, no stagger. Face, in order: fiducials (square upper-left, circle lower-right), 2D barcode of `U` in a reserved strip (not a souvenir billboard), contest headers, each option as oval + name + official emoji sequence.

**Legible and decent-looking** is human factors: high contrast, large type, generous oval vs text, emoji as identifiers not decoration. Pretty is a constraint on the layout function, not an excuse for a second geometry.

Someone may **tweak** a generated ballot (spacing, type, a contest that overflowed). A tweak is a new published definition: boxes move only when `SelectionRegion` and fiducials move with them. Unexported CSS or a hand-moved oval is a designer bug.

## Exhaustive counter fixtures

The same subsystem enumerates wire ballots (mark/no-mark per box) and **renders a test PNG for every variant**, including illegal over/under-votes as expected-fail cases. That suite is what the three counters must pass. [19-wire-ballot.md](19-wire-ballot.md)

## Printer and injector

Ordinary ballots print from the Ballot Definition. Test-oracle services commit a `ZTE.WireBallot` (intent) **before** print. The injector prints that ballot into the physical stream. Scanners see paper. Reveal is after image commitment.

Multiple independent test-oracle services. Collusion of a single oracle with the office is not enough to hide a missed inject.
