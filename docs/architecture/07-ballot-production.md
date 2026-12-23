# 07 — Ballot production

## Why

If the scanner or printer can tell test ballots from ordinary ones before shuffle, the test is theater. Just-in-time injection plus physical shuffle is the point.

## Designer

[NIST Ballot Definition](https://doi.org/10.6028/NIST.SP.1500-20) for geometry and registration marks. Standard grid. The designer **emits known image regions where selections may occur**. Counters and the cleaner only look there. Anything outside those rectangles is a stray mark; none are allowed.

Emoji sequences (`ZTE.EmojiSequence`) on the **ballot face** are a public identifier **when names in a contest are similar**: **party slot, candidate slot, extra uniqueness slots**. Distinct names may omit them. The designer **rejects** missing sequences on similar-name pairs, and lookalikes or collisions when sequences exist. [28-emoji-sequences.md](28-emoji-sequences.md). Separate from the canary in-band grid binding.

The designer **writes** a YAML forest: 2-space indent, aliases where a contest or box is shared (same node, not a copy). XML is not used. [20-yaml.md](20-yaml.md)

## List → layout

The face is a **function of the contest list**, not a page-design app. Input: contests, candidates, party emoji, `U` barcode payload, stock size. Output: [Ballot Definition](https://doi.org/10.6028/NIST.SP.1500-20) geometry plus `ZTE.SelectionRegion`s. Paint (300 dpi PNG, optional print PDF) reads those numbers. HTML is a **preview View** of the same numbers if we want one. Chromium is not the layout engine.

Slice: `services/ballot-production/layout.py` (`layout_ballot`, `paint_png`, `paint_book_png`). Letter 300 dpi. QR of `U/p{page}`. Square UL / circle LR fiducials. Extra registration marks are allowed when they make warp easier (a later style may add UR/LL; that is a new published definition, not a silent paint tweak). Candidates come from the spec list, **not** from registration.

**Pagination is the layout.** Ballots pack as many races as will fit on a sheet (paper is expensive), then emit the next face. It is not an overflow error and not a rare extra. A contest that does not fit the remaining space starts a new page; a contest taller than one content area continues with “(cont.)”. Empty definition is still page 1 of 1 (fiducials + QR). Clerk preview `GET /preview/ballot.png` paints one letter face when `page` is set (1-based); omit `page` to stack faces. `ZTE.BallotBook` is the query body.

Admin (same `/official` console): `SubmitElectionDefinition` is the clerk Submit (forest of definition objects, preflight, all-or-none append). Leaf `DefineContest`, `DefineOption`, `DefineParty`, `DefineReportingUnit`, `SoftDeleteContest`, `SoftDeleteOption`, `SoftDeleteParty`, `AssignStyleContest`, `SoftDeleteStyleContest`, and `PublishBallotDefinition` are **government clerk** commands — one gov key, immediately live. Not 3-of-5 (that stays on the roll). Contest kinds include retention, party, straight-party, party-preference, and activation. The party catalog is this election's qualified list (`ListParties`); option `party_id` and contest `PrimaryPartyIds` point at those abbreviations. Closed primary preview takes query `party_id` (`DEM` / `REP` / `NAV`): geography assigns both nominating races; affiliation hides the other party. Queries `ListContests`, `ListParties`, `ListReportingUnits`, `ListBallotStyles`, `BallotFacePreview`, `PublishedBallotDefinition` still need an enrolled official. Clerk raster `GET /preview/ballot.png` (actor header, optional `precinct_id`, optional `party_id`) paints that style beside the contest list. PNG preview is a human artifact, not a second CQRS dialect. Options are candidates **or** Yes/No on an initiative/proposition.

Default placement is a **standard grid**. No butterfly, no stagger. The packer is the same function everywhere; the **contest list is not**. Local initiatives only appear on some precincts, so pagination and layout hints are **per ballot style**. This slice keys a style by `precinct_id` (later a style may cover several precincts). Face, in order: fiducials (square upper-left, circle lower-right), 2D barcode of `U` in a reserved strip (not a souvenir billboard), optional group headers, contest headers with vote-for, each option as oval + name + official emoji sequence **when that contest has similar names**, optional write-in oval plus handwriting crop, a hairline between contests.

**Layout hints** are clerk knobs, not a second geometry engine: `break_before` starts a sheet; `keep_together` (default true) will not split a race across leftover space ([Voluntary Voting System Guidelines 2.0](https://www.eac.gov/sites/default/files/TestingCertification/Voluntary_Voting_System_Guidelines_Version_2_0.pdf) 7.3-B); `group` prints a section header when the label changes; a hairline is drawn between contests; `divider_after` also draws a rule after the last contest (otherwise the last race has no trailing line). Catalog `DefineContest` stores **defaults**. `AssignStyleContest` puts a race on a precinct and may override those hints. A precinct with no assignments still previews the full catalog so clerks can typeset before attaching locals.

**Write-ins** are optional per contest (`write_in`). The public wire ballot only sees occupancy: the oval is a `ZTE.SelectionRegion` (`mark` = occupied). Handwriting lives in `ZTE.WriteInBox`. Occupied ovals crop that box for humans on a pre-registered list. ZTE does **not** read handwriting. [09-counting.md](09-counting.md).

**Legible and decent-looking** is human factors: high contrast, large type, generous oval vs text, emoji as identifiers not decoration. Pretty is a constraint on the layout function, not an excuse for a second geometry.

Someone may **tweak** a generated ballot (spacing, type). A tweak is a new published definition: boxes move only when `SelectionRegion`s (including `page`) and fiducials move with them. Unexported CSS or a hand-moved oval is a designer bug. Do not “solve” a long list by dropping pagination.

## Exhaustive counter fixtures

The same subsystem enumerates wire ballots (mark/no-mark per box) and **renders a test PNG for every variant**, including illegal over/under-votes as expected-fail cases. Slice: `wire_fixtures.py` (`fixture_suite`). One shard per contest; other races unmarked. Full `2^n` only while a contest has at most eight ovals; larger races emit empty, each singleton, each pair, and all-marked so every region still appears. Public ordinary images are filled or empty bubbles. Write-in occupancy is an oval; handwriting stays off the fixture. That suite is what the three counters must pass. Copies: C++ `zte-counter-cpp`, Go `zte-counter-go`, Rust `zte-counter-rust`. [19-wire-ballot.md](19-wire-ballot.md)

**Interim milestone:** generating that paper is enough for a **hand count**. Scanners and the triple software counters wait; they do not block a canvass on marked sheets. [09-counting.md](09-counting.md).

## Printer and injector

Ordinary ballots print from the Ballot Definition. Test-oracle services commit a `ZTE.WireBallot` (intent) **before** print. The injector prints that ballot into the physical stream. Scanners see paper. Reveal is after image commitment.

**Cached style page, then overlay IDs.** Fiducials, contests, empty ovals, rules, and write-in crops are a function of the style. That raster is hashed (`style_page_hash`) and cached. Printing a sheet copies the cached page and layers QR `{U}/p{page}` plus the `U` note (`overlay_rects`). Two sheets of the same style share every pixel except that overlay. That is ordinary **variable-data printing** (PDF/VT, PPML, transactional inkjet): not a unique typeset per voter. Production shops already do this for VBM — web-fed inkjet (Canon ColorStream class, ES&S Alabama ~8 million ballots in 2024), sheetfed digital (HP Indigo / Xerox iGen, ~90–240 letter ppm), and precinct ballot-on-demand lasers (Runbeck Sentio). Offset shells plus a second inkjet pass for the barcode is the older cousin. Occupancy marks for fixtures fill after the overlay. **The style ink is itself a registration field.** Capture correlates **oval strokes** (and rules / write-in outlines) against `cached_style_page`. Oval interiors change when someone marks; they are not the warp target. Names and the two fiducials still count, but the rings are the discrete marks. Dedicated extra marks remain allowed. Dedicated extra marks remain allowed; they are not required to invent a third printed target when the face already is one. Square UL / circle LR still settle 0/180 cheaply. **PrintDriver** submits a letter PDF (one page per face) over **IPP / AirPrint** via CUPS (`lp`). Query `ListPrinters`. Command `PrintIssuedSheet` (gov clerk) reprints an already issued `U` — it does not mint. Harness uses `MemoryPrintDriver`. Live paper: `ZTE_PRINT=cups`. GET `/preview/ballot.pdf` is the same raster as a human artifact. Device IPP may be XML; CQRS stays JSON. See [PrintDriver.md](../contracts/drivers/PrintDriver.md).

The same cached style is the **scrub base**. A marked camera PNG is never cropped into the public image. Public ordinary publication is `scrub_from_wire`: style page + overlay `U` + occupancy from the agreed `ZTE.WireBallot`. Handwriting stays off. Record `ZTE.ImageSubstitution`. [08-capture.md](08-capture.md), [19-wire-ballot.md](19-wire-ballot.md).

**Minted `U` is random.** [UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-7) embeds a timestamp; a booth photo of the QR would leak when the sheet was printed. Query `NextPrintedCode` returns [UUIDv4](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-4). Layout rejects a UUID-shaped printed code whose version is 7. Ledger **issue facts** stay v7. [22-identity.md](22-identity.md).

**Issued QR is a signature over that U**, not the raw UUID and not a UUIDv7. Payload `{U}/p{page}.{sig}` signs `U`, page, style id, and style-page geometry hash with the jurisdiction issue key. Demo is Ed25519 (`IssueBallotSheet`, query `BallotIssuePublicKey`) and is **not** FIPS 201 PIV. Signature proves the issue key minted that sheet on that style. It does not name a voter. Stuffing still needs door ≈ paper. The issue private key is later a PIV; unlimited clerk minting is still an inventory/custody problem.

**Kitchen poison pack** (`poison.poison_pack`, command `PrintPoisonBatch`): extra letter PDFs that clone an issued `U` or wear a signature from a throwaway key. One pile, not a catalog of one-off atoms. Ledger fact `ZTE.PoisonSheet` (`lab: true`). These rows are **not** `issued_sheets`. Capture must shout (`ZTE.DuplicateSheetEvent`, `ZTE.BadSheetSignature`).

**Publish** (`PublishBallotDefinition`) snapshots `ZTE.BallotBook` as a **template**: barcode payload is `style_id/p{page}`, not a souvenir voter `U`. Query `PublishedBallotDefinition`. On-disk export is a pretty flow YAML forest (`GET /export/ballot-definition.yaml`, wrap 100, `!ZTE.*` tags). CQRS stays compact JSON.

Multiple independent test-oracle services. Collusion of a single oracle with the office is not enough to hide a missed inject.
