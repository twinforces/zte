# RECENTGOALS

## Leftover steal: hub, BOM, closed LAN, test deck, TDP (active)

**What:** Role-filtered desks, 3.2-D software BOM, 14.2-E closed LAN, scanner-blind test deck, five TDP books. Don't Know TA rows.

**Why:** Exodus 20:7 humility plus 2026 slurping of the 326-page VVSG. Not a VSTL SKU.

**How:** `deskAccess.js`; `SoftwareInventory`; `GenerateTestDeck`; `docs/tdp/`; `dont_know` in `vvsg-2.0-ta.json`.

**Hash:** `da7efca43e917bd6239bcdb43cd1797abde311e6`

## VVSG 2.0 TA map and signed hash in glass (active)

**What:** TA 1.4 mapping plus clerk-glass `report_sha256`. Graylog remains the error funnel.

**Why:** VVSG + steal item 1. Not a VSTL. COTS scanners do not GELF.

**How:** `SignedHashValidation`; `vvsg-2.0-ta.json`; OfficialShell; public board hex.

**Hash:** `41bd917a7105ac2fb9d302efad0ad1f4aebc5edd`

## Phase checklists as overlay data (active)

**What:** Five-phase clerk checklists. County overlay is JSON, not a fork.

**Why:** Pre-election, L&A, poll worker, election night, retain/remove. A tick names the actor.

**How:** `/official/checklists`; `CheckPhaseItem`; NH overlay file.

**Hash:** `b2e3decb06ff1802d35841efd637c9576ce37f47`

## Named vouch on Go and Rust HTTP (active)

**What:** Native registration HTTP stores the named vouch on the key, not only Python DuckDB.

**Why:** Dual Go/Rust refuse the same matrix JSON. FastAPI is tests.

**How:** `vouch.go` / `vouch.rs`; `test_named_vouch_tree_and_command_subset` on both binaries.

**Hash:** `6b092f2a14b28e74c27339c622302de2000f1962`

## Named vouch instead of passkeys (active)

**What:** Ledger named vouch as the enrollment process. Command subset per key.

**Why:** Issuance is a sentence someone signs. Authorization stays the published matrix.

**How:** `/official/clerks` vouch form; `vouched_by` on `ZTE.HardwareKeyEnrollment`; no iCloud writer protocol.

**Hash:** `0320279c752b0183a66324cbd4ca850312e8da8d`

## Hardware inventory walk and public CM-8 report (active)

**What:** Public HardwareInventory plus `/official/hardware` typed walk and photo hash.

**Why:** Code to VVSG 14.3-C / 3.2-E and NIST CM-8/CM-2/CM-3 instead of a vendor PDF template.

**How:** Phone browser on official glass; `png_sha256` evidence; Don't Know firmware; Accept/Refuse still the clerk.

**Hash:** `46361ff26a3d2cd930a33aed69bb25913df2c0df`

## Command facts stamp browser and IP (active)

**What:** Ledger command facts carry server-seen IP and User-Agent. RecordHistory paints From / Browser.

**Why:** Lane-shaped inventory includes which glass issued the command.

**How:** `stamp_web` on POST `/commands/*`; HistoryLine fields; clerk table columns. Not a public GET oracle.

**Hash:** `af5212777a0b4271ef860d7c1cdeb147b63df888`

## Config sign-off is a clerk button (active)

**What:** Clerk clicks Accept or Refuse on `/official/config`.

**Why:** Someone has to sign off on detected change.

**How:** Hub card Config; `SignConfigChange`; Pages walkthrough fixture is disagreed so the buttons show.

**Hash:** `0ab9647d142ed32d7c35b7bc638107e054c4c81b`

## Config probe waits for a signed accept or refuse (active)

**What:** Detect config drift; someone with an enrolled key must sign accept or refuse.

**Why:** A probe without sign-off is auto-heal. A SET is a remote patch channel.

**How:** Python module plus pytest; HTTP/SNMP adapter later.

**Hash:** `ca9ffb2d7bfa1e845460f6241b26017545c48c0f`

## Demo header names no crypto ledger (active)

**What:** Walkthrough chrome is `DEMO ENVIRONMENT ONLY (NO CRYPTO LEDGER)`.

**Why:** Spell that this host is not the permissioned ledger.

**How:** Shared constant plus louder `DemoBanner`. Passkey PLACEHOLDER wall still lab-only until a live demo host exists.

**Hash:** `44091650b120d08b254b28b7c696b6bddb59b102`

## Linux contracts harness and web peer (active)

**What:** GitHub `contracts` harness and web-viewmodel pass on ubuntu-latest after the sibling-path fix.

**Why:** CommonCrypto, font metrics, a banned "ocr" substring, and ESM `react` resolution from grumpy-react kept the check red.

**How:** libcrypto SHA-256; Noto Color Emoji + looser ink/fill bounds; handwriting wording; install `react` next to `.ci/grumpy-react`.

**Hash:** `d31d48c2d336e0da7b854c38475fa0d554bfcfbe`

## Pin Fabric 2.5.17 (active)

**What:** Native lab and consume-fabric follow Hyperledger Fabric 2.5.17.

**Why:** The 2.5.16 GO- allowlist was toolchain, not Fabric code. 2.5.17 is the LTS rebuild.

**How:** `VERSION` + `fetch.sh` digests; gateway and `FabricLedgerDriver` read the version file; empty `consume-allow-fabric.txt` body until a new GO- appears.

**Hash:** `fb3778f33dd54bc6edd1fc44ed8baf9492df90ee`

## Contracts CI collection and web sibling (active)

**What:** Pytest collection survives consume tests; web job has sibling grumpy-react.

**Why:** Two GitHub `contracts` jobs failed in ~40s (circular `virtual_election`, missing `grumpy-react`).

**How:** Path-load consume CLI; path-load counting virtual election; checkout + symlink for `file:../../../grumpy-react`.

**Hash:** `683e343559afa9bfa5c12304d32c60be98a4740e`

## Consume pinned Fabric (active)

**What:** Recurse cve-terminator onto the Fabric 2.5.16 pin (binaries + tag source).

**Why:** Chaincode was already joined. The peer/orderer tarball is the trusted blob.

**How:** `consume-fabric` job; allowlist is the current GO- set, not a silence.

**Hash:** `c5950d6b6bac523e192a007987d72830c47f5c56`

## Consume join on GitHub Actions (active)

**What:** Push/PR/nightly `consume.yml` joins scanner ids to cve-terminator.

**Why:** First consume was a laptop pass. The gate belongs on GitHub.

**How:** `scripts/consume_cves.py`; allowlist for Pillow 13.1.0 and time/rustc 1.88. Harness Go 1.26.12.

**Hash:** `425263314701b32e968f4d5f44678de4366d7959`

## Consume-pass lockfile bumps (active)

**What:** Joined cve-terminator hits: rustls/ring/serde_json, Fabric grpc/`x/net`, Go 1.26.12.

**Why:** Launch-day consume. Library pins, not application rewrites.

**How:** Cargo exact pins on rustc 1.84; `go get` on each module. Left Pillow and crate `time` (no wheel / MSRV).

**Hash:** `7e2d56a0f11ca2e68e04e073480fab4859826e0a`

## Rebuild Pages walkthrough (active)

**What:** [https://twinforces.github.io/zte/app/](https://twinforces.github.io/zte/app/) rebuilt from current clerk glass. JSON shop package download is in the static interceptor.

**Why:** Pages was still the occupancy-hash bundle.

**How:** `./scripts/build_static_demo.sh` → `docs/demo/app/`.

**Hash:** `9f0ee21f7cc937eca68a8dd5e073ef4c79998556`

## Printed BMD path is paper out (active)

**What:** Issue a BMD or BOD sheet as paper with `printed_from`. DRE refused.

**Why:** P2.11 leftover. The device is not the ICD. Paper out.

**How:** `IssueBallotSheet`; `test_bmd_issue_is_paper_out`.

**Hash:** `d42baedeeea19a8b8cf55bea67741b1af241974e`

## Ranked contests stay unreadable from oval fill (active)

**What:** Occupancy treats `VoteVariation: rcv` as unreadable. n-of-m kitchen and Lane seed unchanged.

**Why:** P2.10 leftover. Do not count ranks from oval darkness.

**How:** contest_boxes carry VoteVariation; classify in Python/Go/Rust.

**Hash:** `89cd441cbdf266210a17d164f7c22162831090db`

## Split precinct and rotation style hints (active)

**What:** Style-level `rotation_index` and `split_of` on `AssignStyleContest`. Preview oval order follows the offset.

**Why:** P2.9 leftover. Splits and rotation are paper styles, not EMS geography SQL.

**How:** ledger columns; clerk fields; `test_style_rotation_and_split_hints`.

**Hash:** `d0ec354398e345c5aac9b3e411ddcec0d3c050e5`

## Ballot Definition JSON shop package (active)

**What:** JSON shop package at `/export/ballot-definition.json`. Hashes on publish. YAML remains the forest.

**Why:** P2.8 BDF analog without ingesting vendor BDF as truth.

**How:** `shop_package.py`; BallotDesignDesk download; OpenAPI `exportBallotDefinitionJson`.

**Hash:** `c6fa4a44405d6f5df3c887ebf72a0802444c34e6`

## Native capture oval fills (active)

**What:** Go/Rust `CommitImagePair` fills ovals from PNG so `MarginalMarkQueue` is not empty. Kitchen light tick is unreadable. Dual-scan still uses matching wires.

**Why:** Python-only fill left the native mark station blank. Occupancy still is not a scanner total.

**How:** `fills.go` / `fills.rs`; ellipse inset 6 vs white; `test_capture_http_native.py::test_light_tick_native_is_unreadable`.

**Hash:** `47e4d11245ed349d7369b0defd3abcde863dd3f7`

## Occupancy counter hashes on the public board (active)

**What:** Public `SystemIdentification` lists C++/Go/Rust `source_sha256` and `binary_sha256`. Public board “Which software.”

**Why:** Finish P0.3. Observers should not need a clerk to say which occupancy binary counted.

**How:** `system_id.py`; native registration; `App.jsx`; still `39-public-software.png`.

**Hash:** `bbef13951f6feefecba4263b55e65bade04d08fe`

## Clickable GitHub Pages walkthrough (active)

**What:** [https://twinforces.github.io/zte/app/](https://twinforces.github.io/zte/app/) public board plus clerk desks. Writes alert `(this is just a demo)`. Rebuild with `./scripts/build_static_demo.sh`.

**Why:** A stills gallery is not a walkthrough. Occupancy still is not in the browser.

**How:** interceptor + canned fixtures; committed `docs/demo/app/`; Pages rsync already publishes `docs/demo/**`.

**Hash:** `39a620532b2b4b1b2bf4d769db210376998ddefd`

## Mark station, gallery, L&A, ten proofing reports (active)

**What:** Two-party mark station on `/official/marks` (overvote / undervote / unreadable / non-vote). Close-contest gallery. L&A wire hashes. Ten proofing reports on `/official/proofing`.

**Why:** P1.4–P1.7. The $80k EMS desk is classification plus published hashes, not scanner totals.

**How:** `MarginalMarkQueue` / `CloseContestGallery` / `LogicAndAccuracy` / `ProofingReports`; `test_marginal_marks.py` / `test_proofing_reports.py`; shots `35`–`37`.

**Hash:** `621ffd7a103a5b61ace2c664e932370b0e03e6f0`

## Marginal-mark queue (active)

**What:** Public `GET /queries/MarginalMarkQueue`: ovals whose fill sits on the mark/no-mark knob. Clerk Inventory lists them; Cure still records two-party occupancy.

**Why:** P1.4. Close races live in light ticks, not packed ovals.

**How:** `ballot_review.is_marginal`; `test_marginal_marks.py`; Inventory desk section.

**Hash:** `7fdb95bcb7afe8ab55d2a0944258267bac3cc4a5`

## Card inventory and two-party adjudication log (active)

**What:** Public `CardInventory` (tote, ScanStation, pass, unique U) and `AdjudicationLog` (original occupancy vs two-party bits). Clerk `/official/inventory`.

**Why:** P0.1–P0.2. Lane could not answer box remakes or original vs changed marks. Scanner contest totals still refused.

**How:** `inventory.py`; `ballot_review` original_marks; Python/Go/Rust capture; `test_card_inventory.py` / `test_adjudication_log.py`; shots `33-official-inventory.png`.

**Hash:** `3dac60329be868fb072b1900d223e5129c963bd9`

## Public SystemIdentification query (active)

**What:** Public `GET /queries/SystemIdentification`: product, runtime, ledger, Fabric version, occupancy counter names, published style hashes.

**Why:** P0.3. Lane still cannot say which ClearCount counted Nov 3. This is that fact without a clerk memo.

**How:** Python/Go/Rust registration; OpenAPI enum; `pytest tests/harness/test_system_identification.py`.

**Hash:** `0d9b08e925ce5df3d75227995a8cc72add66f071`

## EMS work order ~$80k/year (active)

**What:** P0 close/inventory/adjudication/`SystemIdentification`; P1 marginal-mark station and ten proofing reports.

**Why:** That is the county maintenance check, with public logs.

**How:** [vendor-ems-lane.md](sources/vendor-ems-lane.md) work order.

**Hash:** `9fb73519d06d56fc0a4d0d7287cdd22ecda8aa68`

## Mine public Lane EMS manuals (active)

**What:** Named ES&S / ClearVote features vs ZTE have-refuse-leftover.

**Why:** Overnight mine of what is actually on the open web.

**How:** [vendor-ems-lane.md](sources/vendor-ems-lane.md).

**Hash:** `1802fa9f04694024c309664833492324a09ca248`

## Glossary for gate and friends (active)

**What:** Plain-language dictionary, **gate** first, then Scan/Count/Canary/Audit and A–Z tokens.

**Why:** Docs were terminology-heavy after dual-scan-as-gate.

**How:** [GLOSSARY.md](GLOSSARY.md) as how-to-read step 1.

**Hash:** `713300317c63f91b0ac8b6473ec38db84b4e23b2`

## Scan / Count / Canary / Audit mermaid (active)

**What:** Broad four-stage map, then Scan, Count, Canary, Audit sequences.

**Why:** Keep scanning ≠ counting visible without rereading 08/09/19.

**How:** [33](architecture/33-stages.md); sequences 00 and 03–07.

**Hash:** `0e2e9bed6952eeeb6eb59fea3eaf549ebe4a5c00`

## Dual-scan is only a gate (active)

**What:** Two cameras must agree to commit. The count is the triple reading stripped camera rasters.

**Why:** Dual-scan `WireBallot` was occupancy painted into the gallery.

**How:** `canonicalize_then_strip` substitution; occupancy paint stays fixtures.

**Hash:** `71cb26d3345ee6bcd2cfd6b794570c974abe3057`

## Strip overlay only after orient (active)

**What:** Drop `U` from counter rasters after canonicalize, not before.

**Why:** Overlay rects are meaningless on an unoriented scan.

**How:** `orient.canonicalize_then_strip`; `test_scan_issues.py`.

**Hash:** `944a8406af533d44bc277f71e4ccbf34e00a4a42`

## Public occupancy has no QR; test ballots retired (active)

**What:** Gallery rasters have no overlay `U`. Identified test ballots return 410. Canaries still bind `C||U`.

**Why:** Public QR is a receipt. Test ballots were substitute canaries.

**How:** `layout.occupancy_book_png`; registration 410 `test_ballots_retired`.

**Hash:** `737e92d5130d0092c967ae6d8f3d4b822c458f76`

## Party labels on a second line (active)

**What:** Party affiliation sits under the candidate name, not beside it.

**Why:** ClearVote already did that. Same-line party was a squeeze we invented.

**How:** `layout._option_h` / `kind=party` at `y + PARTY_LINE_H`.

**Hash:** `9a8428a8cb5be43635444846746abf7004013733`

## Join is off the ledger; throttle is not chaincode (active)

**What:** `IssuedSheet` must not name a voter. HTTP join throttle is console detection, not Fabric.

**Why:** Reads are not consensus. Whoever has the blocks has the join.

**How:** `join_on_ledger` on `IssueBallotSheet`; CHOICES / 13 / 22.

**Hash:** `d89fba4b51263b931f0f00fd7f9d5b9967d5f459`

## Throttle the in-person voter↔U join (active)

**What:** Named join of person and sheet `U` is hourly-capped per actor. Over is DETECTED.

**Why:** Mail cannot be made receipt-free. In-person assignment is random, so the remaining office attack is an after-the-fact join of the two maps.

**How:** `VoterSheetJoin` / `JoinThrottleEvent`; `join_throttle.JoinThrottle`.

**Hash:** `e643e3cd87333abc8a60853b9a6ef24e5ccbc591`

## Official ballot identity strip (active)

**What:** Sheet header is Official ballot, county, election date, then page. Not "preview · precinct-id".

**Why:** We treated ClearVote's fat header as waste. Its job is to tell a human this is a ballot, for this county, on this date.

**How:** `layout` identity labels; `_ballot_spec` Lane demo county/date; CHOICES no longer refuses the identity strip.

**Hash:** `23249902b6d71d72b6cf88ebe9ee01a5c57ae6f1`

## Type ladder, section bands, party labels (active)

**What:** Font sizes are a hierarchy. Section bars say Federal / Partisan state / County / City offices. Extra air before Vote-for. Catalog party strings print under names.

**Why:** Multnomah ClearVote already ladders section → office → Vote-for and prints parties. Our faces used "Lane" as a group and skipped affiliation text.

**How:** `primary_style.ballot_group`; `layout` `VOTE_FOR_GAP` / `kind=party`; `DefineOption.party`.

**Hash:** `75ee4e075b5ecc59a17aad990ef0602c77937ef1`

## Minimum type, Bold roles, gray headers (active)

**What:** Contest titles wrap at a 32 px floor instead of shrinking. Bold contest / group vs smaller Vote-for vs body options. Gray header bars with black type.

**Why:** Measure 20-386 on the Dunes demo became unreadable. White on solid black was worse than ClearVote's uneven hierarchy.

**How:** `layout._header_h` / `_contest_title_lines`; drop `_fit_font`; `HEADER_FILL`; `test_header_wraps_at_min_font_with_type_roles`.

**Hash:** `aa804e39ae64b36f41c6854a370e7f72b823630d`

## Instruction rail, group bars, header gap (active)

**What:** How-to rail + section bars + oval gap under contest headers. Dunes still lists every race on one sheet.

**Why:** Copy ClearVote paper language, not their EMS. The first oval was touching the bar.

**How:** `layout._instruction_rail`, `HEADER_GAP`, `group_boxes`.

**Hash:** `6c6fe09f2dc5ab762b2fe02b273c8ade97f0b639`

## Boxed contests and header blocks (active)

**What:** Boxed races with black header bars. Two columns, thin sheet header, square UL / circle LR.

**Why:** Steal the readable ClearVote grouping, not the bulky Multnomah face.

**How:** `contest_boxes` in `layout.py`; `test_contest_box_and_header_block`.

**Hash:** `9ef2d49441708f7f3d5176b2dbdadd79489d59f6`

## Two-column ballots and column_break (active)

**What:** Two contest columns. `column_break` is a catalog/style hint. Lane first-city races use it. Samples and gallery are one page per November style.

**Why:** Match Oregon mailed faces and stop burning a second sheet on Oakridge after the footer grew.

**How:** `layout.py` packer; `DefineContest` / `AssignStyleContest`; Create desk; Lane stamp needles.

**Hash:** `ac0a6acd311c0db6e72d4d6779be396484b1be74`

## Stamp emoji only on similar names (active)

**What:** Lane catalog stamp no longer assigns a sequence to every option. Gallery faces follow the similar-name rule.

**Why:** The sample image still showed glyphs after we said we dropped them.

**How:** `stamp_designer_fields` + similar-name unit test; regenerated `lane-*` and `ballot-sheet` PNGs.

**Hash:** `f4002e8f0f5e5854d9ab962b4d36d0d5c3d75110`

## Style form code (active)

**What:** Footer form mark: `{style_id} · p. n / m` and a Data Matrix of `style_id/p{n}` in style ink.

**Why:** A page-2 shell must not take a p1 overlay. Humans and the camera read the same center-bottom box.

**How:** `test_form_code_is_style_ink_not_overlay`; `requirements.txt` pystrich.

**Hash:** `eeb999b05f0cdacc82cc9fb14d7891e95b5608e2`

## Dual QR UR and LL (active)

**What:** Overlay QRs on the anti-fiducial diagonal. Regenerated disagreement, Lane, marked, and municipal sample PNGs.

**Why:** One torn corner should not lose `U`. Footer pinch showed up immediately: Oakridge is two pages. Two-column packer is next if paper matters; not this slice.

**How:** `layout.py` barcodes list; `test_ll_qr_names_the_sheet_when_ur_is_gone`; gallery Oakridge p. 2.

**Hash:** `761944db1d78987857ebd23ab4fd9053f7117b6f`

## UR QR survives 5 mm (active)

**What:** Overlay walk of 5 mm in all four directions still names `U` and still reads ovals.

**Why:** UL 5 mm died in other ink. UR has white around the barcode. That is the shop tolerance we actually wanted.

**How:** `test_five_mm_overlay_walk_still_names_u` plus 5 mm on the small-walk matrix.

**Hash:** `8645edb784defea4143efafa804158a80bc16960`

## QR upper-right (active)

**What:** Issued QR sits in the upper-right reserved strip, away from left ovals. Regenerated painted sample PNGs.

**Why:** UL was typesetting habit next to the square fiducial. Overlay walk from UR goes into margin, not Ada.

**How:** `layout._paint_chunks` barcode `x`; title stays left of the square. Gallery and disagreement fixtures rewritten. Kitchen platen scans still the old camera set.

**Hash:** `6fae120aa5552cb47271bc8dc8fade26a63bbd64`

## Style PDF and overlay PDF (active)

**What:** Export a shell PDF and a QR/`U` overlay PDF. Walk the overlay in pytest before paper.

**Why:** Two-pass print will misalign. Warp uses ovals. QR off the reserved strip must shout, not silently mark.

**How:** `paint_style_pdf` / `paint_overlay_pdf` / `compose_print_layers`; GET `/preview/ballot-style.pdf` and `/preview/ballot-overlay.pdf`; `test_print_layers.py`. Kitchen IPP stays the composite.

**Hash:** `acc65af5df3dd1ee6afc59c386e2e18d3f3e3cb8`

## Gist #18 similar-name emoji (active)

**What:** Public baseline **#18**: sequences only when names collide. Small catalog. Fake Dan Sullivan is the guy who made us put on an emoji.

**Why:** The gist is the portable rule. Architecture 28 already said it.

**How:** `gh gist edit` Elections.md; repo snapshot and index.

**Hash:** `5f9c86626aeeee25950ada11101106f0352d12d8`

## Emoji only for similar names (active)

**What:** Require emoji sequences only on similar names in the same contest. Distinct names print as names. Unique `U` print is cached style plus overlay.

**Why:** Disambiguation, not a glyph on every option. Industrial inkjet already serializes VBM.

**How:** `emoji_designer.names_are_similar`; optional `DefineOption.sequence`; architecture 28 and 07.

**Hash:** `d515134898d0911a8ec10c3871b9668ef6ab068e`

## Write-in cure and disagreement images (active)

**What:** Dual-scan disagreement fixtures, hand-mark threshold knob, write-in cure with typed-name autocomplete.

**Why:** Reviewers need the hard sheets and a way to type write-ins without reading ink.

**How:** `hand_marks.py`; `RecordWriteInCure`; Cure desk slider + datalist; pytest + web unit tests. Clip `docs/demo/shots/cure-desk.mp4` untracked.

**Hash:** `07f2ca9928b1e204434996398e7e26374011d1ea`

## Ballot review and counter uncountable (active)

**What:** Cure desk shows an oriented ballot image. Each person chooses marks. Contact voter is a log. Uncountable is a counter that cannot commit.

**Why:** Cameras persist. Occupancy triples fail. Humans interpret; they may call the voter.

**How:** `ballot_review.py`; `/official/cure`; counting auto-note on `CounterDisagreement`.

**Hash:** `a5f67b375e48344ac717a420c9460656c5ec8f75`

## Uncountable sheets (active)

**What:** Scanner rejects land in `sheets.uncountable`, not a silent miss.

**Why:** Nothing is 100%. Torn, unreadable, dual-scan mismatch are expected inventory.

**How:** `ZTE.UncountableSheet`; `/official/cure` list; close identity.

**Hash:** `3634d2fe58e55e9935bd668315d78c2cff8c39a3`

## Envelope review and cure (active)

**What:** Clerk `/official/cure` reviews mail envelopes. Count only after accept. Bipartisan T2. 21-day cure.

**Why:** That is the real multi-signoff. Parties watch signatures; they do not register.

**How:** `envelope_review.py`; `MailEnvelopeQueue`; `32-envelope-cure.md`.

**Hash:** `b0aa98cf8d3c9f928787dc860ccbec9caf588018`

## Ballot grok.com allow-list (active)

**What:** Ballot example glyphs are the grok.com disambiguation set. Command matrix legend is still ⏳✅🏛️🚫.

**Why:** The list is for occupancy on ballots, not clerk authorization cells.

**How:** `SLOPPY_EXAMPLE_ALLOW_LIST`; `LAB_PARTY_GLYPHS` 🐴 Democrat / 🐘 Republican.

**Hash:** `cc8b1c2d5c18fd7f2d9729accab93b5dbd3bd0f9`

## CommandMatrix grok.com glyphs (active)

**What:** Clerk matrix uses 🧩🔑🏠⬛ from grok.com, not hourglass/check/building/prohibit.

**Why:** Those four were too subtle on a grid.

**How:** Published legend in `command-matrix.json`; UI fallbacks match.

**Hash:** `2ca275da4210eebca8c05fe01a4e12602c3e4525`

## Party cannot register (active)

**What:** Party role cannot issue RegisterVoter. External oracle is a feed, not a trusted USG.

**Why:** Watchers watch. The official registers. SSA death data is already used and still untrusted.

**How:** `pending_roll` has no party cell; EndorsePending stays.

**Hash:** `c0b09ccb7a0e44fe41a6693c1005e838d7ecd65f`

## Internal vs external oracle (active)

**What:** Internal oracle is officialdom list maintenance. External oracle is outside the office (test ballots now; SSA/ERIC-class later). Matrix cells show as emojis.

**Why:** Office-run oracles self-grade. The grid was unreadable as words.

**How:** `command-matrix.json` legend; `/official/clerks` table; `15-endorsement` origin table.

**Hash:** `4510e67996c813d0f06e553d2e1da2fbabbc1fae`

## Officialdom vs edge roles (active)

**What:** Officialdom shares the command default. Edge roles are precinct, party, canary, observer.

**Why:** Inside the office, do not invent a job that cannot type. Outsiders are the matrix.

**How:** `officialdom` plus fail-closed outsiders in `command-matrix.json`.

**Hash:** `d0ff2249b8fc29423e3b6840b0477a8b8ec3ae8d`

## Role × command matrix (active)

**What:** Published role × command cells and versioned EndorsementPolicy m/n. Clerk glass and pending responses use that policy.

**Why:** Stop saying 3 of 5 as a slogan. Dual stacks refuse the same matrix.

**How:** `docs/contracts/command-matrix.json`; `GET /queries/CommandMatrix`.

**Hash:** `f724be6930b408671a79e1e16aebd8e628ab5f5f`

## Register picker, correction, event log (active)

**What:** Precinct and find-voter popups on Register; one Propose correction; Catalog ElectionEvent inspect.

**Why:** Clerk glass still leaked UUIDs and hid correction and the EEL list.

**How:** `precinctUnits.js`; `RegisterDesk` RelationPopup; `schemaCatalog` `ElectionEvent`.

**Hash:** `c147794fca0562a46ad397db44cae519cb66ea81`

## Create sequences and pending endorse (active)

**What:** Unique occupancy sequences on Queue option; already-signed pending rows say already signed.

**Why:** A clerk UI build of Ward 5 could not publish a face or finish ten 3-of-5 adds.

**How:** `optionSequence.js`; `PendingInbox` `seatAlreadySigned`.

**Hash:** `9f6fde6ffc77feaa04cc8971bd7b222eabd1448e`

## Default why ends with for testing (active)

**What:** Official why defaults to “{action} for testing”. Lane seed writes that onto facts.

**Why:** The inspector should show a lab reason on every imported row.

**How:** `auditTrail.js` `defaultWhy`; seed `BALLOT_WHY` / `ROLL_WHY`.

**Hash:** `7840d6e280027b06cfd47522441b4be91ba545ef`

## Official who / what / why bar (active)

**What:** Sticky clerk why under official nav; who and what are the seat and desk.

**Why:** Every live mutation already has a card. The trail also needs a reason.

**How:** Audit bar; `CommandMeta.why`; RecordHistory already reads `why`.

**Hash:** `35cb887e20858024104605e715e608174cdc3a6b`

## Catalog search/inspect for roll and devices (active)

**What:** `/official/schema` searches and inspects voters, keys, pending 3-of-5, printers, captures, and published faces.

**Why:** Those lists were desks, not catalog rows.

**How:** `ListVoters`; `ListPublishedBallotDefinitions`; inspect-only schemas; Vite `ListCaptures` → :8001.

**Hash:** `c70dee803abd0b63c9718b308bf3d8cca0b7728e`

## Ballot design is a catalog schema (active)

**What:** Search/inspect precinct styles; edit BallotFormat; publish the definition.

**Why:** Design belongs in the same engine as party and contest.

**How:** `BallotDesign` on `/official/schema`; Design desk still paints the face.

**Hash:** `22936fdb51f03f468977ca37a2ada1194cc5723c`

## Catalog desk for every schema object (active)

**What:** One clerk desk searches, inspects, and edits every catalog type.

**Why:** The engine is done; the desks should consume it.

**How:** `/official/schema`; `schemaCatalog.js`; leaf `postCommand`.

**Hash:** `ffb75f1b76fe9b078a23bc68e1cd3c0e26683283`

## Command POST flushes the query cache (active)

**What:** Every Command POST drops kit TTL and in-flight list GETs.

**Why:** A list from before Submit is not the catalog after Submit.

**How:** `postCommand` → `flushOnWrite("POST")`.

**Hash:** `4a52750cb42a250b53c1b4b1ebd832d6a49d2ea4`

## Create party and unit use EditForm (active)

**What:** Party and unit Create forms are EditForm on the same keys as the tables.

**Why:** The engine is table / inspector / form, not a pile of KvcFields.

**How:** `CreateDesk.jsx` EditForm.

**Hash:** `94637ec3274a3faa0fa1fe6875b4b416ab219d60`

## Register lookup is a vertical table (active)

**What:** Lookup inspector is TableHelper keys, turned vertical.

**Why:** Same label map as Create tables.

**How:** `VerticalTable`; RECORD_PATHS titles.

**Hash:** `6b3c95503d255061e333d50d2344bf73e3d35f1c`

## To-one fields name their list GET (active)

**What:** Each NIST pointer field has a registered request name.

**Why:** Catalog GETs are a repo, not copy-paste in Create.

**How:** `requestRepo.js`; clerk `request:` on FooId fields.

**Hash:** `e35fbcfb09798fb56c92fccc94a35d58244c0679`

## Duplicate clerk list needs are zero cost (active)

**What:** Same list, two places on a desk, one flight. Popups plug in.

**Why:** Parent-threaded catalogs make the UI a tree of props, not widgets.

**How:** `docs/clients/kvc.md`; architecture clients note.

**Hash:** `54a389c7bc384a35570977a771b137dbe677a255`

## QueryGate maps clerk views onto data needs (active)

**What:** QueryGate wrap = view tree becomes data dependency tree.

**Why:** Create popups and desk lists share needs, not copies of arrays.

**How:** `docs/clients/kvc.md`; architecture clients note.

**Hash:** `3f29c993637e188eb10f0018539b2d114f02de50`

## Clerk lists go through QueryGate (active)

**What:** Relation popups wrap with QueryGate. Desk list copies use `useQuery`.

**Why:** The request manager should own TTL and in-flight GETs; the wrapper should own the re-render.

**How:** Create `requests` + `extractRows`; Register / Clerks / RecordHistory `useQuery`.

**Hash:** `2e31547c2a76d54acff37578c2702283279543be`

## Catalog bursts use the request manager (active)

**What:** Clerk desks share the kit cache flight; Create does not skip or retry list GETs.

**Why:** Parallel DuckDB list GETs were flashing 401/500 on bootstrap video.

**How:** QueryGate plus Create `useQueries`; `getQuery` still requires the seat header.

**Hash:** `2582ca50c85ee1ca8e7dc4bf772c8dea81947e26`

## Official queries always send the seat header (active)

**What:** Official list GETs always carry the seat header; Create no longer flashes unknown-actor.

**Why:** A clean Lane bootstrap video cannot start on a 401.

**How:** `getQuery` Headers + retry; `fetchOfficialQuery`; empty precinct style until the popup.

**Hash:** `ac3801e47e28940dc43bb89dae6b740fe5073887`

## Create desk relation popups (active)

**What:** Create to-one (and closed-primary party) fields pick from a catalog overlay.

**Why:** Clerks should search a table and write the id, not type NIST pointers.

**How:** `RelationPopup` on units, parties, contests; draft units carry `id`; `npm test` clerk models.

**Hash:** `d01c9ad3df5ac87bcfb178892be8b9e8e46e716a`

## Drop product-origin names from public docs (active)

**What:** Public ZTE copy has no SkyControl or Skyport names.

**Why:** The clerk kit is grumpy-react.

**How:** Docs, clerk comments, gen_web_models.py, npm test name.

**Hash:** `117c461c9773d8a6177df6368447d866d10b5b86`

## Clerk web uses grumpy-react (active)

**What:** Depend on sibling grumpy-react for form/table/cache; keep clerk models in ZTE.

**Why:** Generic UI kit should not live only in an election repo.

**How:** `file:../../../grumpy-react`; Official `QueryFetcherProvider`; `npm test` clerkModels.

**Hash:** `37e03937b92d9ca18a84d7e3d21094bf24432eb2`

## TableHelper key paths and QueryGate (active)

**What:** Smart tables from key paths with a pencil column; QueryGate so Create and Design share precinct/contest lists.

**Why:** Repeat “list of precincts” queries and hand-built tables are a tax every desk paid.

**How:** `tableHelper.js`; DataTable ✎ → form working copy; Official `QueryGate`; `npm test` tableHelper.

**Hash:** `632b3d8582e9195d7908ef3126fee0397486e6bf`

## Create desk shows query errors (active)

**What:** Surface ListContests errors on Create desk.

**Why:** Empty copy hid a failed fetch when Lane was already seeded.

**How:** `contestsQ.error` next to the catalog.

**Hash:** `3874af9d1e405f6021a8e6baadeb16c0c8a00449`

## Create desk fields all KvcField (active)

**What:** Every Create desk form field is a KvcField bound to clerkModels.

**Why:** Loose inputs had no help, info, or typed errors.

**How:** contest/option/style models; `npm test` kvc gap tests.

**Hash:** `bdc6e3ff191fc7bd92fa2021c2f1104a9491e3d2`

## Generation gap and typed form fields (active)

**What:** Generation-gap client models (generated base, clerk subclass). KvcField: help text, info, human errors.

**Why:** A regen must not eat clerk copy. Validation codes are not the form.

**How:** `generatedModels.js` + `clerkModels.js`; `npm test` kvc gap tests.

**Hash:** `3b70a7d62e7aef90b6766fc631454f80d8c54b8e`

## Commands are transactions; clerk KVC port (active)

**What:** Every Command POST is one nested-safe ledger transaction. Clerk React uses KVC types, TTL query cache, and DataTable from grumpy-react. Models regenerate from OpenAPI.

**Why:** Partial writes on a ledger are weeds. HTML is always a string; lists should load once with a spinny, not per popup.

**How:** registration command middleware; `clients/web/src/kvc/`; `scripts/gen_web_models.py`; `pytest tests/harness/test_command_tx.py`; `npm test`.

**Hash:** `34575c83e412f87cd195bd57acdf32abc668f217`

## SubmitElectionDefinition graph write (active)

**What:** One clerk command takes the forest that would have been successive POSTs, preflights it, then appends every fact or none.

**Why:** The UI cannot sequence call 1, call 2, call 3. People close the laptop after Submit. Partial graphs on a ledger are worse than bad rows in a mutable store.

**How:** `POST /commands/SubmitElectionDefinition`; `election_graph.py`; Create desk queues then Submit; `pytest tests/harness/test_election_graph.py`.

**Hash:** `9d2f8118d9f4599d5c3f670de41fa1512c680317`

## Lane 2026 page stills (active)

**What:** Screenshot the nested Lane gallery pages and hang them on implementation.html.

**Why:** Pages visitors should see the outline, not guess that 196 races live on one contact sheet.

**How:** Headless Chrome 1440×2200 (catalogs 2800); `shots/26-lane-hub.png` … `32-lane-pe26-eugene.png`.

**Hash:** `c04bbb33fea863ac449c116562757a351ff1ff21`

## Lane ballots nested by place and party (active)

**What:** Gallery and Create desk nest contests by geography, then closed-primary party. Design desk previews one letter page, not a stacked book.

**Why:** The May E-019 catalog is 196 races. One page of images or cards is unreadable.

**How:** `docs/demo/lane/`; `group_contests`; `groupContests.js`; Design `page` + `party_id`.

**Hash:** `466b3d36f04b9e42817f1760db271181cec78cb0`

## Lane County 2026 full catalog tests (active)

**What:** Vendor the May 19 2026 primary E-019 proof beside the November general. Pytest parses both and layouts Democratic, Republican, and non-affiliated Eugene/Dunes styles.

**Why:** Storing `PrimaryPartyIds` without filtering would print both parties’ nominating races on one sheet. The kitchen-sink Mayor race never caught that.

**How:** `third_party/lane-county-or/PE26_E_019.pdf`; `primary_style.py`; `tests/harness/test_lane_county_primary.py`.

**Hash:** `762b02b55bd6460ff5428569caa81fdd04feee1f`

## Canonical addresses and NIST page stills (active)

**What:** 990-style Address uses plus unrounded points; NIST gallery stills; schema humility inventory.

**Why:** Do not assume we know more than working systems. Do not round the stored coordinate.

**How:** `address.py`; AddressUses; SCHEMA_SUPERSET.md; demo shots 20–25.

**Hash:** `8a4add95207b44b4b7ee1328c956ef3d03e09153`

## NIST gallery and record history (active)

**What:** Organize the Pages gallery by NIST type. Inspect any record’s ledger trail (who, what, why). Stamp writers on append.

**Why:** Types have jobs. Mixing them is how a scanner becomes a counter. Fabric does not version one voter key.

**How:** `docs/demo/nist/`; `RecordHistory`; actor stamp on `append_fact` and sibling APIs.

**Hash:** `e6d04673ff72723093aa76802327164ac3374144`

## Recapture create desk with NIST catalog (active)

**What:** Gallery still of `/official/create` showing this election’s parties, reporting units, and extra contest kinds on the Lane sample.

**Why:** Brian and clerks should see the catalog glass, not an empty form.

**How:** Seed live API; tall still `docs/demo/shots/11-official-create.png`; captions on index and implementation.

**Hash:** `7c9f6e7d13e2e841204f6c2d236f8cc1ce0ef171`

## NIST catalog objects ZTE serves (active)

**What:** Serve the NIST classes that can be facts: reporting units, offices, administration, polling locations, headers, coalitions, extra contest kinds, EEL, voter participation, ballot-request responses, VRI record-results, ERR BallotCounts on precinct close. Refusals in NIST_NO.md.

**Why:** If NIST defined it and it does not break paper, occupancy, or soft-delete, clerks need it. Completeness is not every XML class.

**How:** `nist_objects` table; government Define* plus live RecordElectionEvent / RecordVoterParticipation / RecordBallotRequestResponse; CreateDesk kinds and reporting units; Go/Rust kinds plus DefineReportingUnit and RecordElectionEvent; `pytest tests/harness/test_nist_catalog.py tests/harness/test_openapi_spec.py tests/harness/test_precinct_close.py tests/harness/test_registration_http_native.py`.

**Hash:** `a61276d25f00d7eb723ff2720b19cc7cb417c98a`

## Party catalog, lat/long, clerk card email (active)

**What:** Clerk UI and commands for this election's party catalog, register lat/long plus geocode status, and hardware card → seat/role/email.

**Why:** Parties are election data, not a builtin D/R table. Geocode is slow; 0.0001° is the same building. Clerks are PIV, not passwords.

**How:** `DefineParty` / `ListParties`; NIST lat/long + `colocator`; `EnrollHardwareKey` email; `/official/create`, `/official/register`, `/official/clerks`.

**Hash:** `853af5efb8259c69377c00ab5b8f8574ddf4e34c`

## Absentee reconciliation, in-person overrides mail (active)

**What:** In-person overrides mail; same `U` twice is stuffing; night count is a published delta.

**Why:** Ballot IDs let the door beat an already-counted absentee without rewriting the night tape.

**How:** Capture commands + `GET /queries/AbsenteeReconciliation`; CHOICES / 29.

**Hash:** `dee38265d52b4f28f5bc2375ee48ce8206abef70`

## Command matrix, precinct scope, CompensateCommand (active)

**What:** Published command matrix; mostly one live key; precinct `*` plus `CompensateCommand` in the service.

**Why:** Versioning covers later 3-of-5. Isolation and rollback cannot wait for an audit story.

**How:** CHOICES / 15; registration Python, Go, Rust; Compensation query.

**Hash:** `88e5bec3abf124c673b019ff25bce02784c730b7`

## Virtual election plumbing is the default (active)

**What:** Virtual election CLI runs register / check-in / dual-commit unless `--occupancy-only`.

**Why:** Test code should hit the door, not only oval paint.

**How:** `scripts/virtual_election.py`; Fabric append-only; `test_virtual_plumbing.py` stays DuckDB.

**Hash:** `fb967cb16d9417951952b1d50bdb1fac230f1ed0`

## Virtual election register and check-in (active)

**What:** Run the virtual Lane election through registration, check-in, dual-scan commit, and the counting host.

**Why:** Skip-scan occupancy is not the whole kitchen. People have to exist on the roll and at the door.

**How:** `services/counting/virtual_plumbing.py`; `--plumbing`; `test_virtual_plumbing.py`.

**Hash:** `07a0b331deb1b2147158078030b4302cabee062d`

## Virtual election platen skew and flip (active)

**What:** Pretend platen mistakes on every virtual-election sheet: −10..+10° and a 180° coin flip.

**Why:** Counters should see what canonicalize recovered, not the perfect paint.

**How:** `services/capture/scan_issues.py`; `canonicalize_png` after abuse; `test_scan_issues.py`.

**Hash:** `2455e58fe534f73445dd3d47765f3db2a3a6073a`

## Marked ballots on the demo gallery (active)

**What:** Show a few filled Lane faces from the pretend comic-book election.

**Why:** Empty styles look like a form. Filled ovals look like a count.

**How:** `virtual_election.py --demo-shots`; gallery figures on index and implementation.

**Hash:** `fb97d4c3e763dd1bd06cee71605c4e623b005f86`

## Virtual Lane election (active)

**What:** Assign comic voters to Lane precincts, paint marked occupancy sheets, shuffle, count with Go and Rust.

**Why:** The scanner is not required to prove styles, roll, stray scrub, and the counters agree.

**How:** `services/counting/virtual_election.py`; `scripts/virtual_election.py`; `pytest tests/harness/test_virtual_election.py`.

**Hash:** `8b2554a7aaea98a064e2e92fdc5c3c897b8a8dea`

## Link Pages to grok.me rules (active)

**What:** Point the stills site at grok.me for rules and philosophy.

**Why:** Two sites should not carry the same offer copy.

**How:** [index.html](demo/index.html), [implementation.html](demo/implementation.html), [swagger.html](demo/swagger.html), README.

**Hash:** `7aad6ecee8fce3f609045e451965f4ab3c1edca7`

## Test rows for Lane samples and oracles (active)

**What:** Add four Python lab rows to the Test language tables.

**Why:** Sample ballots, comic roll, felon oracle, and PO-box geolocate oracle were missing from “What is built.”

**How:** [README](../README.md); [implementation.html](demo/implementation.html).

**Hash:** `70cfd346d72bfa15cf868b235b5aeffc047dc15d`

## Plain-language Pages copy (active)

**What:** Demo Pages speak to clerks and funders, not the recapture script.

**Why:** Inside-baseball captions bogged the reader.

**How:** [index.html](demo/index.html), [implementation.html](demo/implementation.html).

**Hash:** `1ea15283e72f7afde49cc7da4eff4433d99d85d7`

## Scale iOS stills to phone width (active)

**What:** Display Simulator captures at phone width on the demo pages.

**Why:** Retina PNGs filled the gallery column.

**How:** `.phone` on iOS figures in [index.html](demo/index.html) and [implementation.html](demo/implementation.html).

**Hash:** `36a6696e317edce76da4a40353cb23500d7c84d1`

## Complete Swagger on the demo site (active)

**What:** Publish the full CQRS Swagger UI on GitHub Pages, not a cropped still.

**Why:** Funders and clerks should read every operation on the demo host.

**How:** [swagger.html](demo/swagger.html); `.github/workflows/pages.yml` copies the YAML.

**Hash:** `290089ce39db0038a2f1c023520c4ea0182235c0`

## Recapture clerk desks on Lane sample (active)

**What:** `/official` stills and public board against the comic roll and E-019 styles.

**Why:** Gallery showed Hopper and a fake Mayor.

**How:** `python3 scripts/seed_lane_election.py --live`; Vite 5173 without `?lab=1`.

**Hash:** `4b080efe537217e065218293b496c89ebb7750e9`

## Per-page stills, hairline, nationwide roll (active)

**What:** One PNG per ballot face. Hairline between contests. Nationwide comic-book roll.

**Why:** Gallery faces, not books. Enough fake voters for a demo election.

**How:** `preview/ballot.png?page=`; `load_comic_addresses`; `seed_lane_election.py`.

**Hash:** `54f775af7ff6d318471fa1d40ecb382f9a22b075`

## Lane County ballot pages and demo oracles (active)

**What:** Screenshot the E-019 styles. Seed comic-book voters on IRS 990 addresses. Felon and PO-box oracles.

**Why:** Enough fake roll to run a Lane County demo election.

**How:** `scripts/seed_lane_election.py`; `ZTE_ORACLE=demo`.

**Hash:** `dceeead57eb5f3791127c6dce6ac3d5e5701961b`

## Lane County proof ballots in the designer (active)

**What:** Parse Lane County Nov 3 2026 E-019 and rebuild precinct styles in the ballot designer.

**Why:** Sample ballots, not a kitchen-sink Mayor.

**How:** `third_party/lane-county-or/`; `tests/harness/test_lane_county_*.py`.

**Hash:** `12957c2c7afe5c573f58f9c08901aac6c4cce02e`

## Recapture NIST clerk stills (active)

**What:** Update demo gallery stills for VRI/ERR/BallotFormat desks and push Pages.

**Why:** Live github.io stills were the old three-field roll.

**How:** [docs/demo/shots](demo/shots/).

**Hash:** `f2881f23d0dd295baae8f5933491cb1bf362dac6`

## Clerk desks cover NIST CDF fields (active)

**What:** Register is VRI, Create is ERR contest fields, Design is BallotFormat.

**Why:** NIST is the schema; the glass was a three-field stub.

**How:** `clients/web/src/vriForm.js` and official desks; registration store keeps the document.

**Hash:** `a63fc4174f016f74b0118b4a1b3bd2142c859ad8`

## Seven AWS plus seven Linux PCs (active)

**What:** Collected AWS bill for seven instances. Seven Linux PCs as the metal match.

**Why:** Five boxes was Fabric-only. Observer, seed, and load-test are extra machines.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `dc248f88146c9ed6e061391c3225bca256f58916`

## Recapture clerk desk stills (active)

**What:** Hub, register, create, and design stills without lab chrome.

**Why:** Gallery was the old one-page console.

**How:** [docs/demo/shots](demo/shots/).

**Hash:** `aec0691cc130973bab6208445ba77ed9d89307b0`

## Rough clerk desks (active)

**What:** `/official` hub plus register, create, and ballotdesign desks. Correction is remove-plus-add.

**Why:** Kitchen-sink `/official` was not a registration desk.

**How:** `clients/web/src/officialPath.js`; Register/Create/BallotDesign desks.

**Hash:** `c14595c1cad80d1c5723bb5141581ca107e04fe8`

## Load-test spot (active)

**What:** One leftover AWS spot for load. Not Fabric, not observer.

**Why:** Hammering CQRS from a peer or from OpenSearch muddies the test.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `2f96eb4a87433ce2217afbeaabf655172ff7bf1a`

## Fabric always-up VM (active)

**What:** One on-demand Fabric VM; four spots. Observer box is not that VM.

**Why:** Spots need a network that still exists.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `441c741e5c5ad736d555d9fe6460992e3fe7174b`

## Observer box vs Fabric spots (active)

**What:** One on-demand sink box; five spot Fabric peers. OpenSearch/Grafana/Graylog not on ledger VMs.

**Why:** Public search and charts are not endorsement. Spot death is only the ledger test.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `66a1257b42f68199b5ea5661ea8704166574a0d7`

## Leftover: collator session, ADF, AWS spots (active)

**What:** One IRL collator session plus ES-590W. AWS spots instead of five PCs. No CL6, no hosted board.

**Why:** Measure the riffle. Spot interrupt is the test. Stills / grok.me cover the board.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `0729412d039df5eaf898d5a53255c794f6fb2cfd`

## KVM in five-PC budget (active)

**What:** Five 64 GB Linux PCs include the 8-port KVM. Public board hosting is not the phone apps.

**Why:** One cluster row. “Bulletin” was lab speak.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `4a7f2117dfa6508f3d64194691370da6b04fa1f2`

## Leftover menu rewrite (active)

**What:** Cheapest-first buy list; print-shop time; 64 GB × 5 + KVM; fraud note only in overview.

**Why:** The table was a lab argument, not a check menu.

**How:** [implementation.html](demo/implementation.html).

**Hash:** `b0a0fc386fb86498f715b1571f415132cd375a8b`

## CL6 lever vs automatic collator (active)

**What:** CL6 gathers one sheet per bin on a pull. Automatics ~$6k–$10k. Riffle stays hands.

**Why:** Do not describe the $150 machine as a shuffle motor.

**How:** [26-shufflers.md](architecture/26-shufflers.md).

**Hash:** `a050450e015b3c479d14ecd8c3772eff922f091b`

## Five-cycle 6-bin riffle (active)

**What:** Hands riffle ~5 cycles ≈ prime-step from 100 piles. \(k \sim U\{2..n\}\) stays unpublished. CL6 is a gatherer.

**Why:** Mix saturates; a 100-bin machine does not exist.

**How:** [26-shufflers.md](architecture/26-shufflers.md).

**Hash:** `0c1f818d99d63c0488dc14f3de952b2744ed162b`

## Not-yet: cheap paper path (active)

**What:** ES-590W $449.99 and Martin Yale CL6 $120–220 on the funder menu.

**Why:** 100-sheet ADF and 6×100-sheet bins are office catalog, not county bindery.

**How:** [implementation.html](demo/implementation.html).

**Hash:** `1a3b1aeb99a2a981abeef482e7b8a90ff5a23105`

## Not-yet: max-RAM Studio (active)

**What:** 512 GB Studio as the funded Mac; five mini-PCs as the cluster alternative.

**Why:** Soldered RAM; fraud reports and DOT work share the box.

**How:** [implementation.html](demo/implementation.html).

**Hash:** `8cafe898196055e7297a5ca1bdcd6bdd71bc2761`

## Not-yet: time vs hardware (active)

**What:** Clerk UIs and live Fabric Jepsen are $0 time. Check buys Studio/collator/ADF/keys/HSM.

**Why:** The menu had charged cloud for work that is routes and Docker.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `2ce738ab571817a79e38a5089acc43d18414c4e6`

## Priced lab menu on implementation.html (active)

**What:** Funder-facing rows with Dec 2026 street prices for Fabric sample, collator, ADF, YubiKeys, public URL.

**Why:** The old leftover list still charged for App Store and hid the real SKUs.

**How:** [implementation.html](demo/implementation.html).

**Hash:** `919334a8ec64c8fe19aa66bec2d1018c90998aa1`

## Implementation gallery language tables (active)

**What:** Pages `implementation.html` Did = README ✅/❌/P/lab tables; latest iOS and web stills on the timeline.

**Why:** The public site was still a prose outline while the README already named languages.

**How:** [implementation.html](demo/implementation.html).

**Hash:** `029bf744e345ae2ef8ec0745b25661a470e55f21`

## iOS canary sheet image (active)

**What:** Canary tab shows the recorded ballot PNG plus occupancy.

**Why:** Volunteers who voted in public should see the sheet, not only a list.

**How:** `CanaryBallot.imageset`; `CanaryView`.

**Hash:** `ec0dd555c0284d40f715fbecece5a9105130c2f9`

## iOS canary view (active)

**What:** Patriot greeting plus occupancy as recorded on the iOS Simulator canary tab.

**Why:** Public volunteers need to see the digital record of their sheet, not an ACK-only wall.

**How:** `clients/ios/ZTE/CanaryView.swift`; `./scripts/ios_screenshots.sh`.

**Hash:** `d07b9ac0f60a687e42ae974a66a3c2815e2425e2`

## Projected-user glass hides lab lectures (active)

**What:** Default `/`, `/official`, and iOS Views are clerk/voter glass. `?lab=1` restores PLACEHOLDER and lectures. Stills recaptured.

**Why:** Demo screenshots were teaching the architecture instead of showing the product.

**How:** `labChrome.js`; iOS Views; [demo](demo/).

**Hash:** `0bc5a3359efc0df3b32068dc4f98fe901e05d90c`

## iOS Simulator screenshots (active)

**What:** SwiftUI ACK and public board. Simulator stills. No App Store.

**Why:** Screenshots need a native View, not a store listing.

**How:** `clients/ios/`; `./scripts/ios_screenshots.sh`.

**Hash:** `630d4ecc2d2fbb97bd213936d6529f46f7197b89`

## Repository layout on the README (active)

**What:** Subdirectory map on the root README.

**Why:** Orientation without tribal knowledge.

**How:** [README.md](../README.md).

**Hash:** `c65f495b8a02c6deb570431fef0cb5e3a1f60f0b`

## Kubernetes is slow, not heresy (active)

**What:** Native laptop first. Compose optional. k8s later for cloud observers if we want it.

**Why:** Docker Desktop thrashes memory. k8s is slow to operate, not technically refused.

**How:** [CHOICES.md](architecture/CHOICES.md).

**Hash:** `67bdfa1a4f0229e8fa5e9c454187022ffffd0538` 

## Native GitHub Actions harness (active)

**What:** `ubuntu-latest` builds C++/Go/Rust and runs `zte-ssl-platform`. Language checkmark tables on the README.

**Why:** Green must mean compiled, not skipped.

**How:** `harness` job; `ZTE_CI_REQUIRE_NATIVE=1`; [github-actions README](../infra/github-actions/README.md).

**Hash:** `814dede8c72b969fd8c9809c38e71c7430ac2532`

## Linux doctor, g++, Fabric tarballs (active)

**What:** Darwin and Linux toolchains. `clang++` or `g++`. Pinned Fabric 2.5.16 for four OS-arch pairs.

**Why:** Precinct boxes will not all be Macs. Do not pretend bootstrap is done if C++ and Fabric only work on darwin-arm64.

**How:** `scripts/cxx.sh`; `scripts/doctor.sh`; [ops/bootstrap.md](ops/bootstrap.md).

**Hash:** `519962ebea45ecd35502695f326858475c129499`

## New-machine doctor and bootstrap (active)

**What:** Doctor names missing compilers. Bootstrap builds the suite and runs the TLS check plus pytest.

**Why:** From-scratch on a new box must fail loud, not skip.

**How:** `scripts/doctor.sh`; `scripts/bootstrap.sh`; [ops/bootstrap.md](ops/bootstrap.md).

**Hash:** `e77fffc719984e1a833fa7b43f8a8b8e1a7930f0`

## rustls platform TLS check (active)

**What:** rustls/ring reject-invalid + Wycheproof, orchestrated by `zte-ssl-platform`. Python is OpenSSL.

**Why:** Production HTTP is Go and Rust. They are different libraries, not the OS.

**How:** `services/ssl-platform/rust/`; [31](architecture/31-ssl-platform.md).

**Hash:** `071e530f988a063f8c628fcd0332d8f8a1a69539`

## Wycheproof on the host TLS libraries (active)

**What:** C2SP Wycheproof vectors through this host’s Go crypto and OpenSSL, plus the tamper handshake.

**Why:** Paranoia is a feature. Our one flipped byte is not the public suite.

**How:** `testdata/wycheproof/`; [ops/ssl-platform.md](ops/ssl-platform.md); [31](architecture/31-ssl-platform.md).

**Hash:** `45d74132e352d88ddc8e9a3c9006415afd8f76c5`

## Platform TLS reject-invalid (active)

**What:** Operator note plus `zte-ssl-platform`: valid handshake works; tampered signature fails.

**Why:** Happy-path TLS and FIPS CAVP miss `goto fail`. mTLS is who may talk only if verify actually ran.

**How:** `services/ssl-platform/go/`; [ops/ssl-platform.md](ops/ssl-platform.md); [31](architecture/31-ssl-platform.md).

**Hash:** `1a979bc625c37806b17de9e588eb92748596da05`

## Revoked-key cache with TTL (active)

**What:** In-process revoked PIV set. Miss is No. TTL plus immediate remember on revoke.

**Why:** Hot path is “not revoked.” Stolen card still dies on the node that applied it.

**How:** `RevokedCache`; `ZTE_REVOKE_CACHE_TTL_SECONDS`; [25-auth-piv.md](architecture/25-auth-piv.md).

**Hash:** `e75725105e986236b2574c8aa50957dec73e4627`

## RevokeHardwareKey (active)

**What:** Immediate attributed PIV revoke. Official `HardwareKey` query.

**Why:** Stolen card must stop signing. Last key for a seat is freeze-shaped, still applied.

**How:** `RevokeHardwareKey`; Go/Rust/Python; [25-auth-piv.md](architecture/25-auth-piv.md).

**Hash:** `31ead68d9ad4547290cb726cd827f8804132dc3d`

## Command×PIV meters and store-drift auditor (active)

**What:** Command `by_actor` plus Go journal-vs-store auditor and operator tattle practices.

**Why:** Count adjustments by card. Detect uncommanded store keys. Chart before paging.

**How:** Timer nest; `zte-ledger-audit`; [30](architecture/30-ledger-audit.md); [ops/ledger-audit.md](ops/ledger-audit.md).

**Hash:** `c76e6a383917a5258b85d5fabfd6921bbb3f9604`

## Boring Image Rectangles (active)

**What:** Shared C++ file SHA-256 and rectangle copy, not called LCD.

**Why:** LCD was a bad name.

**How:** `services/counters/boring-image-rectangles/`; `pytest tests/harness/test_boring_image_rectangles.py`.

**Hash:** `de6790b3f6a7902a2865cc6cc09d9d9ed6316933`

## FastAPI original prototype; Fabric behind LedgerDriver (active)

**What:** FastAPI is the original prototype. Fabric is a `LedgerDriver` plug in the test harness.

**Why:** Pluggable ink. Prototype is not election-night HTTP.

**How:** `app.py` labels; LedgerDriver contract; 17-languages.

**Hash:** `db8aa566f9a67ed179310b58334a246f4d70a629`

## Go load cannon for election-day hot paths (active)

**What:** One Go generator against capture, counting, and registration reads.

**Why:** Those are the live-election loaded pieces. Python is correctness.

**How:** `services/load/go/zte-load`; `pytest tests/harness/test_load_go.py`.

**Hash:** `503c669c21319c14fb88e6e47af1c1c88ba574c2`

## Mark success or error; alert on error_rate (active)

**What:** Entry Timer plus success or error Meter. Alert on errors/entries.

**Why:** Percentage, not the absolute count.

**How:** `error_rate`; native `/metrics`; Grafana `zte_timer_error_rate`; pytest timer + observability + grafana timers.

**Hash:** `1f3dbbc49fbc22f919602f03f7b563c5c64aaa51`

## Timer is Histogram plus Meter (active)

**What:** Timer is Histogram + Meter in Python, Go, and Rust.

**Why:** Adding rate is composition (`mark`), not a new percentile.

**How:** `dw_timer.Histogram`; native `Histogram`; `pytest tests/harness/test_dw_timer.py`.

**Hash:** `b6c45b01984f99114cea1e39a98c689f7f7b891d`

## Go and Rust Timer on CQRS HTTP (active)

**What:** Load-bearing Go/Rust HTTP export the same Timer snapshot as Python.

**Why:** Feature parity. Operators cannot fly a language that has no p95 or rates.

**How:** `services/observability/timer/`; Wrap on four CQRS HTTP pairs; `pytest tests/harness/test_timer_polyglot.py`.

**Hash:** `6e22c5c9ca60608d9d6c474807c4f73da89db98c`

## Timer p95 interpolates; rates stay (active)

**What:** p95 is a real percentile on small samples. 1/5/15 EWMA rates remain.

**Why:** Codahale p95-at-max-until-20 was a war story. Rates are still the heads-up.

**How:** `dw_timer.py`; `pytest tests/harness/test_dw_timer.py`.

**Hash:** `429e79b826543c11c98940f9b94e414ec9c15ee8`

## Counting HTTP in Rust (active)

**What:** Load-bearing counting CQRS HTTP is Go and Rust.

**Why:** Network services under load belong in Go or Rust. Counting had only Go.

**How:** `services/counting/http-{go,rust}/`; `pytest tests/harness/test_counting_http_go.py`.

**Hash:** `dbc926f9fe996459acff74389ce38e1728deaba1`

## Leftover CQRS HTTP in Go and Rust (active)

**What:** Remaining election-day CQRS HTTP is Go/Rust: audit, write-ins, commit/publish, canaries, contests.

**Why:** Python is tests only. Network services under load belong in Go or Rust.

**How:** `services/audit/http-{go,rust}/`; leftover handlers on counting/capture/registration natives; pytest native suites.

**Hash:** `10ac61454e6de15a19474e0d99d5a63c26710820`

## Voter-list and scanning HTTP in Go and Rust (active)

**What:** Load-bearing voter-list and scanning CQRS HTTP are Go and Rust.

**Why:** All network services under load belong in Go or Rust. Python is the harness.

**How:** `services/registration/http-{go,rust}/`; `services/capture/http-{go,rust}/`; native pytest.

**Hash:** `6844f6ffae7675b4066c1bc155fd8be7f01cfdb6`

## Counting HTTP in Go (active)

**What:** Load-bearing counting CQRS HTTP is Go.

**Why:** Python is the harness, not the process under election-night load.

**How:** `services/counting/http-go/`; `pytest tests/harness/test_counting_http_go.py`.

**Hash:** `4796c0a6f8a6d9efbee4255c38c8be8712db7429`

## Occupancy agreement and shuffle in C++ Go Rust (active)

**What:** Agreement and virtual shuffle exist in C++, Go, and Rust as well as Python.

**Why:** The bit-compare and the permutation must not live in only one language.

**How:** `services/counting/agree/`; `services/counting/shuffle/`; polyglot pytest.

**Hash:** `939da744fd9b98691ecf07e46ab54324417eeec8`

## We-did is a subsystem outline (active)

**What:** We-did is what exists, by subsystem. Why is a second section.

**Why:** Implementation details are not the public outline.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `866d098e2c4ae65a733fc70712a786b4195e7bda`

## Why this was necessary (active)

**What:** The public section is why the work was necessary.

**Why:** Five seats are not a universal rule. The IC drop, money, and freeze are.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `dfa6bd9c798bdbe66d2f1349cfea02105532c4d5`

## Zero trust is cybersecurity’s (active)

**What:** We-did attributes the no-trust rule to cybersecurity.

**Why:** Whose standard has to be said.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `3d106deff47feaa6267f3de769b4763c037559ca`

## We-did in plain words (active)

**What:** We-did uses ordinary words a stranger can read.

**Why:** Shorthand fails the man-from-Mars test.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `8604a738786c13ee8bac47835e6fc03e32b441d1`

## We-did Hemingway cut (active)

**What:** We-did is the previous copy with unneeded sentences removed.

**Why:** Cut fat, not the argument.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `eef9c263695170c77af0e97f2a20c34c78b4ed9b`

## We-did is one argument (active)

**What:** We-did is the public point, not the interview.

**Why:** Non-sequiturs are not a review.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `e7423dbc267bb30fa1cc232102b5f2344c990555`

## We-did is why we built it (active)

**What:** Public we-did is the reasons, in original prose.

**Why:** Interview was for understanding, not for quoting.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `3937d6aca671416c865e9215ce12bfbc59343fc4`

## We-did is why it is cool (active)

**What:** We-did is the cool review of the whole system.

**Why:** Examples taught the altitude. The list still has to be complete.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `ee1c7a4a08d7e2b7475dd57547a0feadba91e68c`

## We-did list is three claims (active)

**What:** We-did is ledger, print/scan, canary. Not a component list.

**Why:** Lay readers should leave with three sentences.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `4e4a6b188d01e874454854231b186fc104f02839`

## Implementation gallery in election order (active)

**What:** Docs website explains the running system in election order and by cost.

**Why:** The public offer stays jobs/paper. The implementation dive is the stills site.

**How:** `docs/demo/implementation.html`.

**Hash:** `b507ae7f8816e814f586339b66a2d51bf838b73f`

## gRPC CQRS binding omits id meters (active)

**What:** gRPC is a second binding of the same JSON documents. Meters keep REST op names.

**Why:** Ids do not belong on RPC names. Browsers still speak JSON.

**How:** `services/cqrs-grpc`; `pytest tests/harness/test_cqrs_grpc.py`.

**Hash:** `ad2550f518d73a824b22f010baf2780991453840`

## IPP Scan imaging omits device-id meters (active)

**What:** Capture can pull a page from IPP Scan without putting the device id on the meter.

**Why:** Device IPP is not CQRS. Pytest never needs a box.

**How:** `ZTE_IPP_SCAN_URL`; `pytest tests/harness/test_capture_ipp.py`.

**Hash:** `a0dfa39aa38cee44f622dd72b61af63620004387`

## Redis Streams bus omits payload meters (active)

**What:** Live Redis Streams is an injected client. Unset URL stays Null.

**Why:** Pytest never boots Redis. Counties already run Redis.

**How:** `ZTE_REDIS_URL`; `pytest tests/harness/test_bus.py`.

**Hash:** `9666563fa2be696ed27fade2a7ddbc7a68a4901c`

## TWAIN Direct imaging omits device-id meters (active)

**What:** Capture can pull a page from TWAIN Direct JSON without putting the device id on the meter.

**Why:** The twin is HTTPS JSON. Pytest never needs a box.

**How:** `ZTE_TWAIN_URL`; `pytest tests/harness/test_capture_twain.py`.

**Hash:** `e48b1eb49143743163ab92328e837e53a0adfb18`

## PublishImages counter-jobs omit set-id meters (active)

**What:** Capture fans out counter-jobs at publish without putting the set id on the meter.

**Why:** Agreement is not a job start. Fan-out is not Redis in pytest.

**How:** `fanout`; `pytest tests/harness/test_publish_images.py`.

**Hash:** `9ebbefb1ddbbaa038a925c3887aac13ac766ff16`

## LoadCanaryEnvelope bus omits precinct (active)

**What:** Registration fans out canary-tokens without putting precinct or slip ids on the meter.

**Why:** Fan-out is not CQRS and not Redis in pytest.

**How:** `create_app(bus_driver=)`; `pytest tests/harness/test_canary_claim.py`.

**Hash:** `4bf0fdf2cf38e95d6d1970e88dcd329829befb84`

## PublishImages bus omits set id (active)

**What:** Capture fans out image-set-ready without putting the set id on the meter.

**Why:** Fan-out is not CQRS and not Redis in pytest.

**How:** `create_app(bus_driver=)`; `pytest tests/harness/test_publish_images.py`.

**Hash:** `d083145b10cb821180c334b56abc0ffc75164ee0`

## BusDriver publish meters omit payload ids (active)

**What:** Fan-out goes through a Null/Memory port. Observed meters omit payload ids.

**Why:** Pytest must not boot Redis. Counties will change the broker.

**How:** `BusDriver`; `pytest tests/harness/test_bus.py`.

**Hash:** `dfa7b628b887f230d51e81f622b08f551490c857`

## RLA disagreement alerts omit ballot ids (active)

**What:** Audit shouts official disagreement on paper splits without ballot ids on the meter.

**Why:** DETECTED is not a CVR in a push.

**How:** `create_app(notification_driver=)`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `2b6725e7af7f7de809c9a9eee5b74011be592caa`

## Write-in and occupancy tamper alerts omit ids (active)

**What:** Counting shouts official disagreement on write-in splits and occupancy tamper without ids on the meter.

**Why:** DETECTED is not a CVR in a push.

**How:** `_official_alert`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `6f9f532e84a911c38f8ee011b194ba5d5e85209e`

## Aliveness query meters omit voter id (active)

**What:** Official Aliveness lookups go through the oracle port. Observed meters omit the voter id.

**Why:** Office-run oracles self-grade. Pytest must not boot SSA.

**How:** `GET /queries/Aliveness`; `pytest tests/harness/test_oracle.py`.

**Hash:** `05ebe7cab620866e4841264270ee1a06f8b40974`

## Scan disagreement alerts omit pair ids (active)

**What:** Capture sends an official disagreement push without pair ids on the meter.

**Why:** Dual-scan mismatch is EEL-derived, not a CVR in a notification.

**How:** `create_app(notification_driver=)`; `pytest tests/harness/test_dual_scan.py`.

**Hash:** `95329fdbe5d459f95a6d09606393aec4726039b4`

## Counting official alerts omit set ids (active)

**What:** Counting sends official mulligan and disagreement pushes without set ids on the meter.

**Why:** A cheating stack must shout. The shout is not a CVR.

**How:** `create_app(notification_driver=)`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `16adf7777a8c936d34acb13b30eb9a57306c542f`

## Test-ballot commands omit wire meters (active)

**What:** Seat commands commit and reveal a WireBallot intent. Observed meters omit ids and marks.

**Why:** Paper commitment unlocks reveal. The office ledger is not the oracle.

**How:** `CommitTestBallot` / `RevealTestBallot`; `pytest tests/harness/test_oracle.py`.

**Hash:** `2df2628784d5c44cd6f59e6373968856e4db6f93`

## Eligibility query meters omit voter id (active)

**What:** Official Eligibility lookups go through the oracle port. Observed meters omit the voter id.

**Why:** Office-run oracles self-grade. Pytest must not boot SAVE.

**How:** `GET /queries/Eligibility`; `pytest tests/harness/test_oracle.py`.

**Hash:** `690074ac0604fd92b5f50caa6cd41cc95ef1c61b`

## Registration sends ACKs without voter meters (active)

**What:** 3-of-5 roll mutations emit ACK-only pushes. Observed meters omit the voter id.

**Why:** A push is not a receipt of contest choices, and not a per-voter series.

**How:** `create_app(notification_driver=)`; `pytest tests/harness/test_notification.py`.

**Hash:** `64510178cc047d8d27fb80e80f0b03af4ba14120`

## OracleDriver test-ballot stub omits ids (active)

**What:** Memory oracle commits a WireBallot intent and refuses early reveal. Observed meters omit ids.

**Why:** The office must not solely control test-ballot commit/reveal.

**How:** `OracleDriver`; `pytest tests/harness/test_oracle.py`.

**Hash:** `3fa80211b38a3c888001200206f8bcd93ca75154`

## NotificationDriver ACK stub omits channel (active)

**What:** Out-of-band ACKs go through a Null/Memory port. Observed meters omit the channel.

**Why:** Ballot content in a push is coercion. Pytest must not boot APNs.

**How:** `NotificationDriver`; `pytest tests/harness/test_notification.py`.

**Hash:** `82055c68694e5d42a31232003c64e9ad745f2101`

## Live Fabric peer harness (skip if down) (active)

**What:** Pytest talks to the native gateway when it is listening.

**Why:** Mock transport is not a live peer.

**How:** `tests/harness/test_fabric_live.py`.

**Hash:** `4a891c9593b0077531491280e29ed7f933a6aa6c`

## HTTP 5xx logs GELF without path (active)

**What:** Server faults GELF as the CQRS meter name plus status.

**Why:** 404 volume is not an ops log.

**How:** `observe_http` + `LogDriver`; `pytest tests/harness/test_gelf.py`.

**Hash:** `fe361b914a015a2255e801767b59679d4a6c985c`

## GELF LogDriver UDP to Graylog (active)

**What:** Ops logs go GELF when `ZTE_GELF_UDP` is set. Pytest stays Null.

**Why:** Graylog is not a handler dependency.

**How:** `LogDriver`; `pytest tests/harness/test_gelf.py`.

**Hash:** `880ed1f0e2e6c50da68687df08a881965c72afdd`

## LoadLabHopper command meter omits digest (active)

**What:** LoadLabHopper command timers omit PNG shas.

**Why:** A series per digest hides the office-wide rate.

**How:** `command.LoadLabHopper`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `f7619a7a255337f9137f81ebb0ffb1635a532ad3`

## ImagingDriver capabilities error omits device (active)

**What:** Imaging capabilities failures are a count without device ids.

**Why:** One broken box must not explode cardinality.

**How:** `capabilities.ImagingDriver.error`; `pytest tests/harness/test_lab_hopper.py`.

**Hash:** `1168c7ef755dd544f0a09564a53f352e3a3cc935`

## BulletinBoardDriver publish error omits doc id (active)

**What:** Bulletin publish failures are a count without document ids.

**Why:** One down index must not explode cardinality.

**How:** `publish.BulletinBoardDriver.error`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `d67973c4bcf2a0c1e214e213667754a13191ec24`

## OccupancyDriver agreed_wire error omits ids (active)

**What:** agreed_wire failures are a count without set or ballot ids.

**Why:** One broken sheet lookup must not explode cardinality.

**How:** `agreed_wire.OccupancyDriver.error`; `pytest tests/harness/test_observed_occupancy.py`.

**Hash:** `7f99e354f5126e2e5ae7e9c8cc92d0ba395e2fb5`

## PrecinctMirror query meter omits precinct (active)

**What:** PrecinctMirror query timers omit the precinct id.

**Why:** A series per precinct hides the office-wide rate.

**How:** `query.PrecinctMirror`; `pytest tests/harness/test_observability.py`.

**Hash:** `0a9f7a55f250dbd59a2894442af3a24245c7d595`

## RecordCanaryClaim command meter omits bind (active)

**What:** RecordCanaryClaim command timers omit coupon, `U`, and precinct.

**Why:** A series per slip hides the office-wide rate.

**How:** `command.RecordCanaryClaim`; `pytest tests/harness/test_canary_claim.py`.

**Hash:** `ca2f2c05d18affc14e4ced44a70c6bfe8d9562a5`

## ExpandRLASample command meter omits ids (active)

**What:** ExpandRLASample command timers omit sample and set ids.

**Why:** A series per expansion hides the office-wide rate.

**How:** `command.ExpandRLASample`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `a26af7e1f3050f24ffa3d71bfdc63851b2e31e13`

## SubmitObserverReport command meter omits precinct (active)

**What:** SubmitObserverReport command timers omit precinct and party ids.

**Why:** A series per precinct hides the office-wide rate.

**How:** `command.SubmitObserverReport`; `pytest tests/harness/test_observer_report.py`.

**Hash:** `6b12d6f83e2e982a9988eed636c7a0fea8c0ce02`

## PublishImages command meter omits set id (active)

**What:** PublishImages command timers omit the set id.

**Why:** A series per published set hides the office-wide rate.

**How:** `command.PublishImages`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `794048f9c64f35251c3e93074d3c5e5b6d1e1899`

## ScanNext command meter omits digest (active)

**What:** ScanNext command timers omit digests and source names.

**Why:** Empty hopper is a rate, not a series per file.

**How:** `command.ScanNext`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `1c151fe333477d70bca5136e12d0eef445d5517a`

## OccupancyDriver get error omits set id (active)

**What:** Occupancy get failures are a count without set ids.

**Why:** One broken lookup must not explode cardinality.

**How:** `agreed_wires.OccupancyDriver.error`; `pytest tests/harness/test_observed_occupancy.py`.

**Hash:** `32dbf664976b7bcf2c31bd8b11f491b7e523acf9`

## ListCaptures and ScannerCapabilities query meters omit device (active)

**What:** ListCaptures and ScannerCapabilities query timers omit device ids.

**Why:** One hopper, one series.

**How:** `query.ListCaptures` / `query.ScannerCapabilities`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `c26a23c9b28e65b9f674c15ecd3eb3a02e8475ab`

## ObservedLedgerDriver soft_delete timer omits ids (active)

**What:** Observed ledger soft_delete timers omit record ids.

**Why:** Attribution is not a tag.

**How:** `soft_delete.LedgerDriver`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `b6e2c84a257b3a45132b5b3c1129bbd56bfc9a73`

## CommitImagePair command meter omits sha (active)

**What:** CommitImagePair command timers omit PNG shas.

**Why:** A series per pair hides the office-wide rate.

**How:** `command.CommitImagePair`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `9fffc23645f987813761d39495a207c2ca8966c7`

## RecordRLAComparison command meter omits ids (active)

**What:** RecordRLAComparison command timers omit sample and ballot ids.

**Why:** A series per compared sheet hides the office-wide rate.

**How:** `command.RecordRLAComparison`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `4447b02f13bcb139c9ecb8c1a44b02a37e1b08ab`

## DrawRLASample command meter omits ids (active)

**What:** DrawRLASample command timers omit sample and set ids.

**Why:** A series per draw hides the office-wide rate.

**How:** `command.DrawRLASample`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `234253204ccfbe30cf574fc0c1ea4bb328a6bfda`

## RecordCounterReport command meter omits ids (active)

**What:** RecordCounterReport command timers omit set and counter ids.

**Why:** A series per counter hides the office-wide rate.

**How:** `command.RecordCounterReport`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `c3349d18fb24af07c25bfd21c188879a842fa9a7`

## CanaryEnvelopeStatus query meter omits precinct (active)

**What:** CanaryEnvelopeStatus query timers omit precinct and hour.

**Why:** A series per envelope hides the office-wide rate.

**How:** `query.CanaryEnvelopeStatus`; `pytest tests/harness/test_canary_claim.py`.

**Hash:** `ff545be1a4d268154297084d642182051ed84b64`

## PersonalStatus query meter omits voter id (active)

**What:** PersonalStatus query timers omit the voter id.

**Why:** A series per person hides the office-wide rate.

**How:** `query.PersonalStatus`; `pytest tests/harness/test_observability.py`.

**Hash:** `915124033aafda917ab254cd440ba984a734ab66`

## PublicAggregates query meter omits path (active)

**What:** PublicAggregates query timers omit the path.

**Why:** One public total, one series.

**How:** `query.PublicAggregates`; `pytest tests/harness/test_observability.py`.

**Hash:** `585565b9d9fc1de8106aa36e594280d7ebe1cbbe`

## FirstNameFrequencies query meter omits id (active)

**What:** FirstNameFrequencies query timers omit the query id.

**Why:** Public frequencies are one series.

**How:** `query.FirstNameFrequencies`; `pytest tests/harness/test_observability.py`.

**Hash:** `2e22bfccdd4126cdc2cf3dc5b7eefa45ac2b68ce`

## ObserverReportIndex query meter omits precinct id (active)

**What:** ObserverReportIndex query timers omit the precinct id.

**Why:** A series per precinct hides the office-wide rate.

**How:** `query.ObserverReportIndex`; `pytest tests/harness/test_observer_report.py`.

**Hash:** `a0b6787d06ba28141447791c5dedd54b813eafe8`

## CanaryPage query meter omits bind id (active)

**What:** CanaryPage query timers omit the bind hash.

**Why:** A series per coupon hides the office-wide rate.

**How:** `query.CanaryPage`; `pytest tests/harness/test_canary_claim.py`.

**Hash:** `6a4de6ec87b2a019240297759b071b50b739d5c6`

## PrecinctClose query meter omits path (active)

**What:** PrecinctClose query timers omit the path.

**Why:** One close query, one series.

**How:** `query.PrecinctClose`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `1a7bd4fedc7b6545fe2b56dc342c970846105801`

## ImageSubstitution query meter omits sha (active)

**What:** ImageSubstitution query timers omit the original PNG sha.

**Why:** A series per cleaned file hides the office-wide rate.

**How:** `query.ImageSubstitution`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `df9dc78db4831e99ded59de1b8f8db90848f326a`

## BadSheetSignature query meter omits ids (active)

**What:** BadSheetSignature query timers omit sheet ids.

**Why:** A series per forged QR hides the office-wide rate.

**How:** `query.BadSheetSignature`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `064b31745f7ddf4b8d070260f8b69dae50235353`

## DuplicateSheetEvent query meter omits U (active)

**What:** DuplicateSheetEvent query timers omit sheet `U`.

**Why:** A series per duplicate hides the office-wide rate.

**How:** `query.DuplicateSheetEvent`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `5d91bca5e8acdf5a5c7ff6fd85e521a6e3249d4d`

## StrayMarkEvent query meter omits sha (active)

**What:** StrayMarkEvent query timers omit the PNG sha.

**Why:** A series per scribble hides the office-wide rate.

**How:** `query.StrayMarkEvent`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `dab8ebbd7533f06b67d0f5e408135425a29c81aa`

## PublishedImageSet query meter omits set id (active)

**What:** PublishedImageSet query timers omit the set id.

**Why:** A series per published set hides the office-wide rate.

**How:** `query.PublishedImageSet`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `0486946c93a50edafc5429058b638efc0709300d`

## ImageSet query meter omits path (active)

**What:** ImageSet query timers omit the path.

**Why:** One inventory query, one series.

**How:** `query.ImageSet`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `4448a71480cd9279a68f665ebd4f40560f08e63e`

## CounterDisagreement query meter omits set id (active)

**What:** CounterDisagreement query timers omit the set id.

**Why:** A series per split set hides the office-wide rate.

**How:** `query.CounterDisagreement`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `849c19875da026e03bce57335d96a3364d270e26`

## RLAPaperDisagreement query meter omits ids (active)

**What:** RLAPaperDisagreement query timers omit sample and ballot ids.

**Why:** A series per split sheet hides the office-wide rate.

**How:** `query.RLAPaperDisagreement`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `7da1896eb4d30f740e5a0c576a2e66c0715aa3d0`

## healed soft_delete PartitionedLedgerDriver timer omits ids (active)

**What:** Healed partitioned soft_delete is a Timer without record ids.

**Why:** The refuse path is not the heal path.

**How:** `soft_delete.PartitionedLedgerDriver`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `8ba9423ca21e5d27d0d0de43ac849e44b347a0f0`

## handlers do not import Grafana (active)

**What:** Service Python must not import Grafana, including for timers.

**Why:** A dashboard JSON is not a handler dependency.

**How:** `test_handlers_do_not_import_grafana`; `pytest tests/harness/test_grafana_timers.py`.

**Hash:** `ac710f3b94b55d755c866d801a824d7b25161f04`

## OccupancyTamper query 200 omits set id (active)

**What:** OccupancyTamper 200 timers omit the set id.

**Why:** Hits and misses share one series.

**How:** `query.OccupancyTamper`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `ccb09baa59b0019b07f16e4e71581032885691a8`

## OTLP timer POST includes m5_rate and m15_rate (active)

**What:** Live OTLP timer export includes the 5- and 15-minute EWMA.

**Why:** A 1-minute-only POST is a truncated Timer.

**How:** `m5_rate` / `m15_rate`; `pytest tests/harness/test_observability.py`.

**Hash:** `b589bea85063305baae28a57b4d15b7f977734fe`

## ImagingDriver emit error count omits device id (active)

**What:** Imaging emit failures are a count without device ids.

**Why:** One broken box must not explode cardinality.

**How:** `emit_image.ImagingDriver.error`; `pytest tests/harness/test_lab_hopper.py`.

**Hash:** `9c8d2297244ef681f96af0b11789fd0b83d294df`

## RecordVirtualShuffle command meter omits ids (active)

**What:** RecordVirtualShuffle command timers omit set and counter ids.

**Why:** Same rule as the query meter.

**How:** `command.RecordVirtualShuffle`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `239d55680637d5008b55a0c1a50e4ec05d7546a0`

## RLADiscrepancy query meter omits ids (active)

**What:** RLADiscrepancy query timers omit sample and ballot ids.

**Why:** A series per sheet hides the mismatch rate.

**How:** `query.RLADiscrepancy`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `ff3c157ff437d49616e65584d738fbf58e31a788`

## RLASampleBias query meter omits set id (active)

**What:** RLASampleBias query timers omit the set id.

**Why:** A series per biased list hides the office-wide rate.

**How:** `query.RLASampleBias`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `9039b1f23df1024ec644cdb0158cdd7e8480d6ec`

## Grafana timer dashboard charts OTLP p95 (active)

**What:** Grafana has a timer dashboard beside the bulletin.

**Why:** Operators must chart p95 where the Timer lives.

**How:** `zte-timers.json`; `pytest tests/harness/test_grafana_timers.py`.

**Hash:** `4afe02e447625c10612369e7d0a10a7bc767deda`

## partitioned append times; refuse stays a count (active)

**What:** Successful partitioned appends are Timers. Refuses stay counts.

**Why:** p95 of ink is not the partition shout.

**How:** `append.PartitionedLedgerDriver`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `4f9d6b200db1b0ce770488d6ceaeec24018a18cd`

## TriggerMulligan command meter omits set id (active)

**What:** TriggerMulligan command timers omit the set id.

**Why:** Same rule as the query meter.

**How:** `command.TriggerMulligan`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `557ceed34f55f297440e53e3f29d929b8c36cdad`

## eSCL capabilities.ImagingDriver omits device id (active)

**What:** eSCL capabilities is a timer without device ids.

**Why:** One box is not one series.

**How:** `capabilities.ImagingDriver`; `pytest tests/harness/test_capture_escl.py`.

**Hash:** `dce3645180c6ee5da3eed1dc970dd4fab37b33e9`

## PrintDriver submit error count omits printer id (active)

**What:** Print submit failures are a count without printer ids.

**Why:** Ghost queues must not become metric cardinality.

**How:** `submit_pdf.PrintDriver.error`; `pytest tests/harness/test_print_ipp.py`.

**Hash:** `7bf57a1008a9bd5f33bc08148ea8282e03fbf73d`

## RLASample query meter omits ids (active)

**What:** RLASample query timers omit sample and set ids.

**Why:** A series per sample hides the audit load.

**How:** `query.RLASample`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `493535a7505c85976f1f13eda232fb5e14a02b10`

## WriteInDisagreement query meter omits crop id (active)

**What:** WriteInDisagreement query timers omit the crop id.

**Why:** A series per crop hides the split rate.

**How:** `query.WriteInDisagreement`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `c0980e2b8a4b5df62fab45b8fae492955f754463`

## WriteInMarks query meter omits crop id (active)

**What:** WriteInMarks query timers omit the crop id.

**Why:** A series per crop is not an office-wide heads-up.

**How:** `query.WriteInMarks`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `47991752dc0b35e4e1b27bf783cd5a835c54e28a`

## audit OccupancyTamper query error omits set id (active)

**What:** Audit tamper-query errors omit the set id.

**Why:** Same meter identity as counting.

**How:** `query.OccupancyTamper.error`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `e60abfe3ba1f6001c898be7116060c54a6f6c39a`

## Boring Image Rectangles does not decode JPEG (active)

**What:** Boring Image Rectangles has no image codec.

**Why:** Stored PNG bytes are the object. Decode is not geometry.

**How:** `rects.cpp`; `pytest tests/harness/test_boring_image_rectangles.py`.

**Hash:** `bdb634569f35fd8933866884dae90cebe6d15f51`

## OccupancyTamper query error omits set id (active)

**What:** OccupancyTamper query errors omit the set id.

**Why:** A series per set hides the office-wide tamper rate.

**How:** `query.OccupancyTamper.error`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `cfe0bb772c6bd9d6d575bee00dc8ced951e1c0d3`

## Grafana notes p95 lives on ObservabilityDriver (active)

**What:** Grafana bulletin copy disclaims p95.

**Why:** Operators must not hunt histogram in OpenSearch documents.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `8124836d16b74822210c7519a4c59716fa464044`

## VirtualShuffle query meter omits ids (active)

**What:** VirtualShuffle query timers omit set and counter ids.

**Why:** A series per shuffler is not an operational heads-up.

**How:** `query.VirtualShuffle`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `44e95f720dbae82839d015a528573ec8ed33966c`

## Mulligan query meter omits set id (active)

**What:** Mulligan query timers omit the set id.

**Why:** A series per contest is not an operational heads-up.

**How:** `query.Mulligan`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `d19d2cf1bf210cba6cc2d93591d31e7cdd07fabd`

## ImagingDriver time() meters (active)

**What:** Live ScanNext times `emit_image.ImagingDriver`.

**Why:** A hopper wrapper only pytest constructed is theater.

**How:** `observe_imaging`; `pytest tests/harness/test_lab_hopper.py`.

**Hash:** `36a0cd0e48b47961a28a0eab6708b39c1e07b450`

## registration wraps PrintDriver (active)

**What:** Live PrintIssuedSheet times `submit_pdf.PrintDriver`.

**Why:** Spool meters must fire on the registration path.

**How:** `observe_print`; `pytest tests/harness/test_print_ipp.py`.

**Hash:** `38a8fc65cce412e3a0cb4ff2e6fa96c07b173f42`

## PrintDriver time() meters (active)

**What:** Print port timers omit job and PDF ids.

**Why:** A histogram per job id is not a queue health signal.

**How:** `ObservedPrintDriver`; `pytest tests/harness/test_print_ipp.py`.

**Hash:** `79c056b706a8a9469d921bb3c9df4d7e82832618`

## registration wraps Fabric with ObservedLedgerDriver (active)

**What:** Live registration Fabric appends time `append.LedgerDriver`.

**Why:** A wrapper only Jepsen constructed is theater.

**How:** `observe_ledger`; `pytest tests/harness/test_fabric_ledger.py`.

**Hash:** `034645faa3e16514e7dc0a24ae1324e88841b5dc`

## OTLP time() posts p95 and m1_rate (active)

**What:** Live OTLP timer export includes p95.

**Why:** Grafana cannot chart a duration-only POST as a histogram.

**How:** `OtlpObservabilityDriver.time`; `pytest tests/harness/test_observability.py`.

**Hash:** `903c03405c89cbb98b7978badd45e614337edbb5`

## Dropwizard 1/5/15 EWMA rates (active)

**What:** Timer rates are EWMA, not only count/elapsed.

**Why:** The 1-minute rate is the throughput heads-up next to p95.

**How:** `Meter.tick()`; `pytest tests/harness/test_dw_timer.py`.

**Hash:** `3b6772e69d6358ad50fb5ca9397b6beb1628c8df`

## Dropwizard time() histogram plus rate (active)

**What:** method.op timers expose p95. Errors are a separate count.

**Why:** The 95% mark is how you see a stall before the mean moves.

**How:** `dw_timer.Timer`; `pytest tests/harness/test_dw_timer.py`.

**Hash:** `3c8f0fdc59d4a163b8a1c7ec2dbd6d091b3445f5`

## CounterAgreement query meter omits set id (active)

**What:** CounterAgreement queries meter the op, not the set.

**Why:** Ids are cardinality and a leak.

**How:** `query.CounterAgreement`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `e6ee4486c837068b96b0b72e5ccb7207208bd28f`

## OccupancyWires query meter omits set id (active)

**What:** OccupancyWires queries meter the op, not the set.

**Why:** Ids are cardinality and a leak.

**How:** `query.OccupancyWires`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `bfa06e5b52f94badda1bc61cbaf25a46edebb056`

## Capture wraps ObjectStoreDriver (active)

**What:** Live capture object store calls are metered without SHA-256 tags.

**Why:** A wrapper nobody installs is theater.

**How:** `observe_store`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `2eda450aa3cc4609efa661d51876ad0e526c5941`

## ObservedObjectStore method.op meters (active)

**What:** Object store meters omit digests.

**Why:** Hash-as-tag is an id series.

**How:** `ObservedObjectStore`; `pytest tests/harness/test_observed_object_store.py`.

**Hash:** `69000ba37f52c4918369c8372ba628e00fc97942`

## Occupancy from_env wraps when obs is set (active)

**What:** Env occupancy construction takes the same obs sink.

**Why:** HttpOccupancyDriver would otherwise skip meters.

**How:** `from_env(obs)`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `951b6a63cf4e04f131e37428816c24351c259103`

## Registration stamps Fabric observability (active)

**What:** Live Fabric invoke counts when registration has an obs sink.

**Why:** The gateway meter did not fire from CQRS HTTP.

**How:** stamp `obs` on `FabricLedgerDriver`; `pytest tests/harness/test_fabric_ledger.py`.

**Hash:** `6d592e4fb7be831088a069d09f0847d6578425b7`

## Services wrap BulletinBoardDriver (active)

**What:** All four CQRS services meter bulletin publish.

**Why:** A wrapper only pytest constructed is theater.

**How:** `observe_board`; `pytest tests/harness/test_bulletin_board.py tests/harness/test_counting_http.py`.

**Hash:** `eadc23efeb5e311bd101c0d902295a7b2a5aa974`

## Audit wraps OccupancyDriver (active)

**What:** Audit occupancy lookups are metered without `U`.

**Why:** Paper comparison volume is a hot path.

**How:** `observe_occupancy`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `49521a5f9d75d6940479a30b9d09cb42702c6363`

## Counting wraps OccupancyDriver (active)

**What:** Live counting occupancy calls are metered.

**Why:** A wrapper nobody installs is theater.

**How:** `observe_occupancy`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `7c0d0df0a4339d14ffca023745039e52c5e8fb91`

## Occupancy put meters (active)

**What:** Occupancy writes meter without `U` or set ids.

**Why:** The wrapper has to be the object counting actually calls.

**How:** `put_agreed.OccupancyDriver`; `pytest tests/harness/test_observed_occupancy.py`.

**Hash:** `c443c28b95852f524daaffe4e13d46076f6489dd`

## ScanDisagreement query meter omits pair id (active)

**What:** Capture disagreement queries meter the op, not the pair.

**Why:** Ids are cardinality and a leak.

**How:** `query.ScanDisagreement`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `b25620b1d792106b4883725307890499be87df11`

## Fabric gateway invoke meter (active)

**What:** Gateway invoke/query meters omit fact ids.

**Why:** Endorsement volume without leaking the roll.

**How:** `invoke.FabricLedgerDriver`; `pytest tests/harness/test_fabric_ledger.py`.

**Hash:** `a0c10f05f9315b9fbcc101fc24b53697a74a547f`

## Partition nemesis meter (active)

**What:** Split-brain refusal is `partition.LedgerDriver`.

**Why:** Jepsen failure must be countable without voter ids.

**How:** `PartitionedLedgerDriver`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `85b59b994820becb0bda742165f32e9aba144795`

## Capture GET no-store (active)

**What:** Capture queries are not browser-cached.

**Why:** Dual-scan DETECTED must not linger as a 200.

**How:** capture middleware; `pytest tests/harness/test_capture_http.py`.

**Hash:** `c9aea1ced6d972788b991b5bc10b5de2670f1983`

## OTLP posts method.op meter names (active)

**What:** Live OTLP count export is the meter name, not a path tag.

**Why:** Grafana/Tempo cannot chart a stub.

**How:** `OtlpObservabilityDriver`; `pytest tests/harness/test_observability.py`.

**Hash:** `13d2c07c763e472867465b74f7d5ea8325ec629d`

## ObservedBulletinBoard method.op meters (active)

**What:** BulletinBoardDriver meters are method.op without document ids.

**Why:** Image-set ids as tags would fan out the public copy.

**How:** `ObservedBulletinBoard`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `0d2b4f59c35962d0f26bb24fd482e145ca336d70`

## ObservedOccupancyDriver method.op meters (active)

**What:** OccupancyDriver meters are method.op without ballot ids.

**Why:** Cardinality of `U` would hide a hot path and leak paper ids.

**How:** `ObservedOccupancyDriver`; `pytest tests/harness/test_observed_occupancy.py`.

**Hash:** `8f02e826cbfa829a719650ca795717ab4e3a0baa`

## ObservedLedgerDriver method.op meters (active)

**What:** Ledger calls meter as `method.LedgerDriver`.

**Why:** One wrapper, not a count in every Duck and Fabric method.

**How:** `ObservedLedgerDriver`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `e331980d83e0f9caba89b9b9b35288e4ba87066d`

## Fabric list_facts is invoke order (active)

**What:** Fabric facts order by ink, not wall clocks.

**Why:** `issued_at` is a claim.

**How:** `_FabricGateway.order`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `cf8278113af5ea851e9a6a781f3814903a766a75`

## CQRS meters are method.op (active)

**What:** CQRS HTTP meters are `command.RegisterVoter`, not `zte.http`.

**Why:** Dropwizard/Micrometer identity is method.op. Ids must not be cardinality.

**How:** `observe_http`; `pytest tests/harness/test_observability.py`.

**Hash:** `aef9cae62bec6ed058786c3dc5508585c4cc1bf0`

## PartitionedLedgerDriver wraps Fabric (active)

**What:** The partition nemesis wraps Fabric the same way it wraps Duck.

**Why:** Split-brain refusal is a port rule, not a Duck rule.

**How:** `LedgerDriver` Protocol; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `8664b04261bf6d11ebcea412e3317fcb96477c57`

## Jepsen concurrent Fabric soft-delete (active)

**What:** Concurrent Fabric soft-deletes keep eight unique attributions.

**Why:** The live driver was untested under the same race as Duck.

**How:** `_FabricGateway`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `03eaaea366273f94745d7f7596ebddaa8c98bb8d`

## Fabric append idempotency key (active)

**What:** Fabric retries with the same key do not dual-write.

**Why:** The Duck fake already did this; the live driver did not.

**How:** `idempotency_key` on invoke; `pytest tests/harness/test_fabric_ledger.py`.

**Hash:** `86f6fc8d591e59c992ed2f8f9ed9625421210aeb`

## Grafana ScanDisagreement panel (active)

**What:** Grafana queries dual-scan mismatches on the bulletin.

**Why:** A camera split nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `3a1fa0a43de1a042281be9ea2b5355e8a1554c9f`

## Publish ScanDisagreement (active)

**What:** Dual-scan mismatch lands on the bulletin without wire ballots.

**Why:** The public must see cameras that disagree.

**How:** `ZTE.ScanDisagreement`; `pytest tests/harness/test_dual_scan.py`.

**Hash:** `93866e628a5a65674a54258de6d9d724feb038d6`

## ImageSubstitution query (active)

**What:** CQRS read for the cleaned public PNG hash.

**Why:** The command stored the substitution; the query was missing.

**How:** `GET /queries/ImageSubstitution`; `pytest tests/harness/test_stray_marks.py`.

**Hash:** `be690384ceb60718e97fe459a3b737ff276e1669`

## BadSheetSignature query (active)

**What:** CQRS read for a QR that does not verify.

**Why:** ImageSet listed forgeries; the named query was missing.

**How:** `GET /queries/BadSheetSignature`; `pytest tests/harness/test_poison_pack.py`.

**Hash:** `f5138533c7e20c196fe43e2be440d7a5721fae7b`

## DuplicateSheetEvent query (active)

**What:** CQRS read for a second sheet with an already-committed `U`.

**Why:** ImageSet listed stuffing; the named query was missing.

**How:** `GET /queries/DuplicateSheetEvent`; `pytest tests/harness/test_capture_attacks.py`.

**Hash:** `954130603e87df31f7c81d0e1f9fc60c854b2488`

## StrayMarkEvent query (active)

**What:** CQRS read for margin ink that is not dust.

**Why:** ImageSet listed strays; the named query was missing.

**How:** `GET /queries/StrayMarkEvent`; `pytest tests/harness/test_stray_marks.py`.

**Hash:** `4afea5b6374bdee78a4fe6eb1dd24b8d96b540a8`

## ScanDisagreement query (active)

**What:** CQRS read for cameras that disagree on occupancy bits.

**Why:** Dual-scan mismatch lived only on ImageSet and the 409 body.

**How:** `GET /queries/ScanDisagreement`; `pytest tests/harness/test_dual_scan.py`.

**Hash:** `102b78a64a160ede41aa782778f4b82f1b5d4e76`

## Jepsen partition refuses soft-delete (active)

**What:** Soft-delete during a partition is explicit failure, then one history after heal.

**Why:** Append-only nemesis left a second door.

**How:** `PartitionedLedgerDriver.soft_delete`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `7f21390cc922f99086d0f6de3fa0adbe59ed80b3`

## Mulligan bulletin ids per stamp (active)

**What:** Public mulligan docs key by image set and recorded time.

**Why:** `mulligan:set-1` hid the previous decision.

**How:** `bulletin_doc_id`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `9ac085b503e4579a9e58bec444629cca026cc89a`

## Grafana VirtualShuffle panel (active)

**What:** Grafana queries attested virtual shuffles on the bulletin.

**Why:** A permutation nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `a96eb2c736cd45f87963f150c9fb6cbeabf32530`

## Grafana ObserverReportIndex panel (active)

**What:** Grafana queries public observer counts on the bulletin.

**Why:** A captain index nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `24aa962e83c9bd9bab03a3b7e32ebfa9756ca31f`

## Grafana PublishedImageSet panel (active)

**What:** Grafana queries published cleaned-hash indexes on the bulletin.

**Why:** A public image list nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `07c6f4a9ed00e863a0551e9b96bc457ac7bbb24c`

## PublishedImageSet query (active)

**What:** CQRS read for the public cleaned image-set index.

**Why:** The command published; the query was missing.

**How:** `GET /queries/PublishedImageSet`; `pytest tests/harness/test_publish_images.py`.

**Hash:** `c9d8b7955f9e8a5f82fd0fd8aca529d381c6b033`

## Grafana Mulligan panel (active)

**What:** Grafana queries recorded mulligans on the bulletin index.

**Why:** A government decision nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `c0c6ed6d53d0a5634419dd0d62b0d5a4bb6f05c3`

## Grafana CounterDisagreement panel (active)

**What:** Grafana queries three-counter splits on the bulletin index.

**Why:** A split nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `c1e63935ae3615d80d57fc8347da7b2459e9f5c8`

## Grafana RLAPaperDisagreement panel (active)

**What:** Grafana queries split RLA paper readers on the bulletin index.

**Why:** A paper split nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `4f0cf1b4ff1fcce330f574576099add8f31d5c20`

## Grafana WriteInDisagreement panel (active)

**What:** Grafana queries split write-in humans on the bulletin index.

**Why:** A human split nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `9a05802fb5afe57cd32c294a0772631f6b1dd9c6`

## Grafana RLADiscrepancy panel (active)

**What:** Grafana queries paper≠CVR detections on the bulletin index.

**Why:** A mismatch nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `34e75731e0bcd259968181735a27d5d6bb0d4b05`

## Grafana RLASampleBias panel (active)

**What:** Grafana queries biased-sample detections on the bulletin index.

**Why:** A clerk-picked order nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `9e27d7a449108448ef107f18d88bc8f4c1338b10`

## Grafana OccupancyTamper panel (active)

**What:** Grafana queries OccupancyTamper documents on the bulletin index.

**Why:** A detection nobody can count is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `40d90e3485cc23e48157be8e4a584b75012df3e7`

## RLA bulletin ids per sheet (active)

**What:** Public RLA detections key by sample and sheet `U`.

**Why:** `rla-discrepancy:samp-1` hid the previous ballot.

**How:** `bulletin_doc_id`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `7f81865394616187d578576f2bf538db5e55f95f`

## ObserverReportIndex query (active)

**What:** CQRS read for public observer counts.

**Why:** Captains filed reports; the public query was missing.

**How:** `GET /queries/ObserverReportIndex`; `pytest tests/harness/test_observer_report.py`.

**Hash:** `31aa01ca381adfd273d2ebd0f3c5c04c028ae6d1`

## RLAPaperDisagreement query (active)

**What:** CQRS read for split RLA paper readers.

**Why:** Publish without query left the detection on the bulletin only.

**How:** `GET /queries/RLAPaperDisagreement`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `5e428d0dba24c422e555e48c04f665312ffce739`

## RLADiscrepancy query (active)

**What:** CQRS read for paper occupancy that differs from CVR.

**Why:** Publish without query left the detection on the bulletin only.

**How:** `GET /queries/RLADiscrepancy`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `7e8eef451d93d3da28ea16f2819eb595d5d18356`

## CounterDisagreement query (active)

**What:** CQRS read for a three-counter split.

**Why:** The named detection lived only as a nested field.

**How:** `GET /queries/CounterDisagreement`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `fb840c7553b64674254bfeba976fd0ef31678c15`

## WriteInMarks query (active)

**What:** CQRS read for the human write-in choice.

**Why:** The command stored the resolution; the query was missing.

**How:** `GET /queries/WriteInMarks`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `39828ac40de98404f932eca69a590790b4e76675`

## WriteInDisagreement query (active)

**What:** CQRS read for split write-in humans.

**Why:** Publish without query left the detection on the bulletin only.

**How:** `GET /queries/WriteInDisagreement`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `ac259abf11939680ed3826fdc56f11e96975275a`

## RLASampleBias query (active)

**What:** CQRS read for a clerk-picked RLA order.

**Why:** Publish without query left bias on the bulletin only.

**How:** `GET /queries/RLASampleBias`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `c073b0b6074f1b76e9f02a699d5c995ca60d006a`

## VirtualShuffle bulletin ids per counter (active)

**What:** Public shuffle docs key by image set and counter.

**Why:** `virtual-shuffle:set-1` hid the other stack.

**How:** `bulletin_doc_id`; `pytest tests/harness/test_bulletin_board.py tests/harness/test_counting_http.py`.

**Hash:** `390eb2e129f3c1ab3f8b9b9ddb534bf3c1dd6161`

## Boring Image Rectangles copy-rect (active)

**What:** Boring Image Rectangles copies a packed grayscale rectangle. Occupancy classifiers stay in each counter.

**Why:** A shared oval library would be one bug in three costumes.

**How:** `zte-boring-rects --copy-rect`; `pytest tests/harness/test_boring_image_rectangles.py`.

**Hash:** `355f40fa7b47f27c7e98ac757c95122690fccb2d`

## OccupancyTamper query (active)

**What:** CQRS read for occupancy digest mismatch.

**Why:** Publish without query leaves the detection on the bulletin only.

**How:** `GET /queries/OccupancyTamper`; `pytest tests/harness/test_rla_sample.py tests/harness/test_counting_http.py`.

**Hash:** `85bf03b79ff563738d91fb627d31c243a124c69e`

## OccupancyWires vs agreement digest (active)

**What:** Occupancy query checks the agreement digest. Mismatch is DETECTED.

**Why:** A swapped MemoryOccupancy after agreement is a cheat.

**How:** 409 `occupancy_tamper`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `03d37e7630cf5c44cc831d1a824fa44d03a1c54d`

## Boring Image Rectangles file SHA-256 (active)

**What:** Boring Image Rectangles hashes stored bytes. Occupancy classifiers stay in each counter.

**Why:** A shared mark library would be one bug in three costumes.

**How:** `zte-boring-rects --sha256`; `pytest tests/harness/test_boring_image_rectangles.py`.

**Hash:** `baad74ab16fe434738be6618c082137f9e018408`

## Bulletin ids per image set (active)

**What:** Public occupancy and RLA docs key by image set so they do not clobber.

**Why:** `latest(type)` as the only store hid the previous precinct.

**How:** `bulletin_doc_id`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `5db89b377c850a99407f02f77bc3ab36aecb1f77`

## Mulligan query (active)

**What:** CQRS read for a recorded mulligan.

**Why:** The command published; the query was missing.

**How:** `GET /queries/Mulligan`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `93b52afe41e32a670ea96cb5b3ec0b6dff0061b3`

## VirtualShuffle query (active)

**What:** CQRS read for attested virtual shuffle order.

**Why:** The command was public; the query was missing.

**How:** `GET /queries/VirtualShuffle`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `d3427f7ebee96b1045d5d37e397ad473e91e363e`

## Grafana occupancy and RLA panels (active)

**What:** Grafana ZTE folder shows occupancy agreement, digest, RLA `n`, and detections.

**Why:** A bulletin nobody can look at is theater.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `12bcc9f56981005f8507c06babb2ff6d6baf38cb`

## Publish occupancy tamper (active)

**What:** Occupancy digest mismatch lands on the bulletin.

**Why:** A rewritten CVR copy must be public DETECTED.

**How:** `ZTE.OccupancyTamper`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `4f379e13682f884e3b1b5b87cf344ce4077b68b0`

## Publish biased RLA sample (active)

**What:** Clerk-picked sample order is a public detection.

**Why:** The biased-RLA attack must show up on the bulletin.

**How:** `ZTE.RLASampleBias`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `c22adf3b3f6f7fa6edaa577a2ee8e08124f79857`

## Audit OccupancyWires query (active)

**What:** Audit serves OccupancyWires through OccupancyDriver.

**Why:** RLA and observers share one query name on both services.

**How:** audit `GET /queries/OccupancyWires`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `0e2c53405590fc6f2eebfc1bb7f4a7441384ddd8`

## Publish mulligan decision (active)

**What:** Mulligan is a public recorded decision.

**Why:** Detection is not a void. The decision still must be visible.

**How:** `ZTE.Mulligan` on BulletinBoardDriver.

**Hash:** `f452fbd0d59fd61f486106b5bd8677b00896ff16`

## Publish virtual shuffle (active)

**What:** Per-counter virtual shuffle order is public.

**Why:** Scan-order hiding must be attested, not private.

**How:** `ZTE.VirtualShuffle` on BulletinBoardDriver.

**Hash:** `6c995d181e9ac5c9fa8eba1b60389963737225fa`

## Publish write-in disagreement (active)

**What:** Write-in reader split lands on the bulletin.

**Why:** Occupancy ovals are public; a name fight must be too.

**How:** `ZTE.WriteInDisagreement`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `ace0db5a028bf03b975269f5567babd8cfa21c63`

## OccupancyWires as_of (active)

**What:** OccupancyWires documents stamp `as_of`.

**Why:** Bulletin documents need a clock.

**How:** `occupancy_wires_doc`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `a6d68bbbc9efb048d30a6cc371e06ac21ddc9f7e`

## Occupancy wires_sha256 tamper (active)

**What:** Rewritten occupancy wires with a stale digest are DETECTED.

**Why:** A bulletin copy that lies must not become the RLA CVR.

**How:** `HttpOccupancyDriver` `tampered`; 409 `occupancy_tamper`.

**Hash:** `b668ec3cd3084b44e8e04d29a4ed2579d351ed5c`

## CounterAgreement occupancy_sha256 (active)

**What:** CounterAgreement points at OccupancyWires via `occupancy_sha256`.

**Why:** Two public facts must name the same occupancy digest.

**How:** counting `app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `fe29c0a66135cbecb3d280d0a86cd562870d082e`

## Occupancy wires_sha256 (active)

**What:** Agreed occupancy documents carry `wires_sha256`.

**Why:** Observers need a digest of the public occupancy copy.

**How:** `occupancy_wires_doc`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `7c8c404afc4efca087ac7d8651f50821101586ad`

## Publish RLA paper and CVR detections (active)

**What:** Paper split and paper≠CVR land on the bulletin, not only in the 409 body.

**Why:** A DETECTED event that is not public is theater.

**How:** `ZTE.RLADiscrepancy` / `ZTE.RLAPaperDisagreement`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `4a2a8e429fad4246106f5b37f7b9f494d4e274f6`

## Publish occupancy on the bulletin (active)

**What:** Agreed occupancy wires and disagreement events go on the bulletin.

**Why:** RLA and observers need a public copy that is not a clerk export.

**How:** counting `BulletinBoardDriver`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `b7045a4e589e2169e6cf8b8e0231a7f86fbe263d`

## OccupancyDriver HTTP (active)

**What:** Audit fetches agreed occupancy from counting over HTTP. Memory stays the harness.

**Why:** A shared Python object is not a county deployment.

**How:** `HttpOccupancyDriver`; `ZTE_COUNTING_URL`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `5a178b2574573fab2a1a419550b0730603a1e38b`

## RLA occupancy from CounterAgreement (active)

**What:** RLA paper reads against occupancy published by three matching counters, not a clerk body.

**Why:** A clerk-chosen CVR wire is the biased-interpretation attack after a fair sample.

**How:** `MemoryOccupancy` shared by counting and audit; `OccupancyWires`; `clerk_cvr_forbidden`.

**Hash:** `2dde74c9e7af562baf7267318cdeca0c43badf4f`

## RLA paper vs CVR comparison (active)

**What:** Two humans vs published occupancy on a sampled `U`. Disagreement DETECTED. Expand stays a command.

**Why:** A sample without a paper comparison is theater. A single reader is a biased interpretation.

**How:** `POST /commands/RecordRLAComparison`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `477c9eaa0835a8c2ee99fbc93a1c78c4b7ab3dda`

## RLA sample on a public seed (active)

**What:** `DrawRLASample` / `GET /queries/RLASample`. Public seed. Alpha is a knob. Biased claimed order DETECTED.

**Why:** OpenAPI already named the query. A sample without an attested seed is a cheat.

**How:** `rla.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `c685db54cc6131ac75ab927b842d1a443303a904`

## Write-in human marks HTTP (active)

**What:** Crop occupied write-in boxes, then two humans mark a list. Disagreement DETECTED. Handwriting is not on the bulletin.

**Why:** The crop helper was not a command. Software must not read the ink.

**How:** `CropOccupiedWriteIns` / `RecordWriteInMarks`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `af85fb0020eb1475b4b091ee0b66a9cf88699c59`

## Virtual shuffle CQRS HTTP (active)

**What:** `POST /commands/RecordVirtualShuffle` records `ZTE.VirtualShuffle` for one counter and one image set.

**Why:** Attested order belongs on the CQRS wire, not only in a Python helper.

**How:** `virtual_shuffle.virtual_shuffle`; counting `app.py`.

**Hash:** `54b7014038138ab08aefbe253821c347596bc6a7`

## Ledger ink, not brand (active)

**What:** `LedgerDriver` is the ink. Fabric is first because it exists. Hashgraph/Hedera is not a swap.

**Why:** Brand details are not 3-of-5. We do not tally on a public chain.

**How:** CHOICES + 00 + 05.

**Hash:** `169bb41c62b0428de7840ce6133d89001e8b614e`

## Observer report intake (active)

**What:** Audit CQRS `SubmitObserverReport`. Public grain is precinct/party counts. Narrative is not on the bulletin.

**Why:** Observer intake was named and empty. Extra observer-body types are refused.

**How:** `services/audit/`; `pytest tests/harness/test_observer_report.py`.

**Hash:** `ea0f1380260a2892b76fa76b6ef973982aa61f07`

## Publish canonical images (active)

**What:** Capture `PublishImages` publishes cleaned hashes. `/public/objects` serves those bytes. Originals stay permissioned.

**Why:** Public ordinary images are substitutions. The bulletin is not the camera roll.

**How:** `publish.py`; `pytest tests/harness/test_publish_images.py`.

**Hash:** `29bee4ff070d256d742218a7de6abaeba3c29482`

## Counting CQRS HTTP (active)

**What:** `POST /commands/RecordCounterReport` and `GET /queries/CounterAgreement`. Third report agrees or 409 DETECTED. Mulligan is recorded, not an auto-void.

**Why:** OpenAPI already named the commands. Modules without HTTP are not a service.

**How:** `services/counting/app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `e63c6804a6b5f05a685d6bcb820e37decf297d9c`

## Write-in crops for humans (active)

**What:** Occupied write-in ovals crop `WriteInBox` from the camera PNG. Two people mark a pre-registered list or `not_on_list`. Disagreement DETECTED.

**Why:** Software must not read handwriting. Occupancy bits are not a name.

**How:** `writein.py`; `pytest tests/harness/test_writein_humans.py`.

**Hash:** `833a2cf063eaebc852f271e83377e2865318d8b7`

## Virtual shuffle at count (active)

**What:** Each CounterDriver sees a permutation of the committed set. Attested seed. Totals still agree.

**Why:** Scan order is a side channel. The collator does not permute software input.

**How:** `virtual_shuffle.py`; `pytest tests/harness/test_virtual_shuffle.py`.

**Hash:** `70dfe7a075c64f8c46e8288ff6bb2a4a27071c10`

## Vote-for-1 per counter (active)

**What:** Each occupancy binary applies most-filled when `vote_for` is on the geometry. Ties overvote. Occupancy suite unchanged.

**Why:** Capture already had the knob. Counters must not share Python `interpret_contest`.

**How:** `pytest tests/harness/test_vote_for_one.py`.

**Hash:** `bc977c820f506a9d4ea8492dcf111ec7dd619fbf`

## Occupancy NIST CVR/ERR hashes (active)

**What:** Occupancy `WireBallot` bits become a CVR report and ERR-shaped contest totals. SHA-256 of canonical JSON. Flipped bits DETECTED on hashes.

**Why:** CounterDriver output is NIST, not a private dialect. Hashes must not mix.

**How:** `nist_out.counter_report`; `pytest tests/harness/test_nist_cvr.py`.

**Hash:** `a79dc90a663eb264bce2035a520c777f81708350`

## Count-triple occupancy DETECTED (active)

**What:** Three occupancy `WireBallot` lists either agree or emit `ZTE.CounterDisagreement`. No averaged marks.

**Why:** One cheating stack must shout. Averaging would hide it.

**How:** `agree.compare_occupancy`; `pytest tests/harness/test_count_triple.py`.

**Hash:** `e5fd270bf3821d37d6a2f2ba046672e8c36b8574`

## Rust occupancy counter (active)

**What:** Rust `zte-counter-rust` reads the same fixture PNGs and emits occupancy `ZTE.WireBallot` bits.

**Why:** The triple is C++, Go, Rust. A copied fill function would collapse it to one vendor.

**How:** Median darkness after a 7 px oval shrink. `pytest tests/harness/test_rust_counter.py`.

**Hash:** `d20349fc17d52249091f870fe6d2764bdf3c3a2b`

## Go occupancy counter (active)

**What:** Go `zte-counter-go` reads the same fixture PNGs and emits occupancy `ZTE.WireBallot` bits.

**Why:** A second independent stack is the point of the triple. Sharing C++ fill would be one vendor.

**How:** Mean darkness in a 0.6-radius ellipse. `pytest tests/harness/test_go_counter.py`.

**Hash:** `29d487e0c0c10365f472f46fde91a1202b3c9480`

## First C++ occupancy counter (active)

**What:** C++ `zte-counter-cpp` reads fixture PNGs plus published ovals and emits occupancy `ZTE.WireBallot` bits.

**Why:** The public suite was a box with no consumer. Classification must not be Python.

**How:** Inner-half ellipse luma vs the 10% knob. `pytest tests/harness/test_cpp_counter.py`.

**Hash:** `47b8ad4af9b4184a102b822de51ca1bd3c85f5a7`

## Laptop Jepsen LedgerDriver (active)

**What:** Jepsen minimum suite against the ledger port on one process. Partition is a nemesis, not a second folder.

**Why:** A driver that loses a soft-delete is worse than a disposable DuckDB file.

**How:** `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `13cb215a4d2717a71aefb8076a63525d8055678e`

## Spoil/void/walk-away close facts (active)

**What:** Precinct close is a query over attributed logs. Spoil-then-replacement is one successful vote.

**Why:** 1 person = 1 vote cannot live only in dataclasses.

**How:** `GET /queries/PrecinctClose`; `RecordSheetVoid` reasons spoil / void / fleeing.

**Hash:** `90ef2ba3bb8cd8ef61adc8e958584e490c213404`

## Capture DETECTED fixtures (active)

**What:** Stuffing vs 1 person = 1 vote. Dual-scan mark flip is DETECTED. No IRL shirt tests.

**Why:** Registration already had attack fixtures. Capture close math had to shout on extra paper.

**How:** `pytest tests/harness/test_capture_attacks.py`.

**Hash:** `b1df9ed2e430fbfe7cd3037a2d5e03a73bbb942a`

## ObservabilityDriver Null sink (active)

**What:** Metrics/traces behind a driver. Default goes nowhere. Grafana may be native.

**Why:** Driver principle. Compose Grafana is optional. Pytest must not need Tempo.

**How:** `pytest tests/harness/test_observability.py`; `./infra/grafana/native/up.sh` if grafana is on PATH.

**Hash:** `73959845d544d455b920e17b51d91730a6d61307`

## Capture notes canary image commitment (active)

**What:** Live dual-scan commit tells registration that `U` exists. Reveal after that hop, not a lab `NoteImageCommitment` only.

**Why:** Envelope claim plus cameras were two islands. Public canary page must wait on paper that actually committed.

**How:** `pytest tests/harness/test_canary_from_capture.py`; set `ZTE_REG` when capture and registration both run.

**Hash:** `4ed1a4b221ea4613eebcbc7feb3083901f767a80`

## Rules gist #17 operational close (active)

**What:** Gist baseline **#17**: people identity, EAC inventory, 6–12 bin collator, one-camera dual-scan.

**Why:** If gist and notes disagree on rules, fix the gist. Operational hardware is the baseline.

**How:** Public `Elections.md`; local snapshot in `docs/sources/`.

**Hash:** `c0db5a9470dc76f8249c2facfe5a1e26cbdceaff`

## One person, one successful vote (active)

**What:** Public count is unique persons with one counted commitment. Voids and the rest are logs. Laptop Jepsen, not a folder cluster.

**Why:** People vs VOID math is the close. Extra Fabric/DuckDB directories are not partitions.

**How:** `pytest tests/harness/test_close.py`; [29](architecture/29-ballot-reconciliation.md); [13](architecture/13-jepsen-ledger.md).

**Hash:** `e5e10aca99d2033435393607eceaa03241458b36`

## Variable-count 6–12 bin riffle (active)

**What:** \(n\) bins on the collator (6–12, default 10). \(k \sim U\{2..n\}\) riffles. No process log.

**Why:** That is the hardware that exists. Random \(k\) keeps pass count unpredictable.

**How:** [26](architecture/26-shufflers.md); `python3 scripts/collator_shuffle.py --bins 10 --sheets 100`.

**Hash:** `5ff3640fe4ea44014b23a6cd7645ad261e615b6d`

## Canary claim/reveal HTTP (active)

**What:** Slip QR `C` plus paper `U` bind on the claim. Reveal after image commit. Envelope is physical remaining.

**Why:** Architecture 23/22 / gist #16. Not coded until this slice.

**How:** Registration commands; `checksum_id` domain-separated SHA-256.

**Hash:** `a4ac32d0c81d0a265cb471bad85648689806bf60`

## OpenSearch bulletin and Grafana (active)

**What:** Public frequencies land in OpenSearch. Grafana is provisioned against that index. Compose default stack listens.

**Why:** Observers should not have to trust the clerk UI. Graylog waits on profile `logs`.

**How:** `BulletinBoardDriver`; `docker compose up -d`; registration `ZTE_OPENSEARCH_URL`.

**Hash:** `e3d6a78ca36371af5a6fd06a24d4200125a61ed6`

## Kitchen platen dual-scan ingest (active)

**What:** Live eSCL against the ET-2750: close stuck jobs, platen JPEG, QR upsample. Camera PNGs in `tests/harness/kitchen/`.

**Why:** One glass, two passes, pair by `U`. Spec XML is not the box.

**How:** `EsclImagingDriver`; `ten_ballot.py ingest`; replay `test_kitchen_scans_replay_as_camera_evidence`.

**Hash:** `4255cb547dfa083bd2ef335cb18e47eac75d065d`

## Rules gist #16 canary bind (active)

**What:** Gist baseline **#16** matches 23/22: slip QR `C`, bind hash on the claim, reveal after commit.

**Why:** If gist and notes disagree on rules, fix the gist.

**How:** Public `Elections.md`; local snapshot in `docs/sources/`.

**Hash:** `a5a5ba8fbcdd816e47b8b21ffca025b9fc69f62f`

## Canary slip QR and bind hash (active)

**What:** Slip is one QR (`C`). Claim is the bind hash, not bare `U`. Reveal after commit.

**Why:** Coupon is single-sheet. Precinct should not store which QR to pull from the box.

**How:** Registration HTTP in `canary.py` + `RecordCanaryClaim`. Live capture notes `U` on `CommitImagePair`.

**Hash:** `8da4f8a4d2b2587018b736d559d7a129bf39b980`

## Oval strokes and platen stray (active)

**What:** Register to oval rings. Stray does not count printed-face residual after a 3 px style dilate.

**Why:** Ovals are the marks we care about. Hello and the smiley are strays; a shifted rule is not.

**How:** Outline mask in `orient`; dilated style in `stray.extra_ink_pixels`.

**Hash:** `319ad406594735c0f77a754778996e47b37be3df`

## Style-page correlation (active)

**What:** Live canonicalize correlates the scan to the cached style page after the two fiducials.

**Why:** Known text is registration. Corners are not the only ink we painted.

**How:** Text-patch `matchTemplate` + ECC in `orient._register_style`. Mask overlay, corners, oval interiors, write-ins. Callers pass `book`.

**Hash:** `f5ee8fff8d2fd7db7a82a648d90b4085151deeb7`

## Style ink as registration (active)

**What:** Cached style page is a registration field. Overlay, oval interiors, and write-in crops are the mask.

**Why:** We produce the style, then overlay `U`. That invariant ink is already on every sheet of the style.

**How:** Architecture lock in 07/08/CHOICES/14. Two-point fiducial warp remains the live path.

**Hash:** `2819b2fdbde63891f1596b525309898fad8713ee`

## Fine affine from two fiducials (active)

**What:** Canonicalize pins UL square and LR circle onto published centers after 0/180.

**Why:** Shifted/skewed platen scans read empty ovals. Write-in fill of 0% on a heavily marked kitchen sheet was registration, not threshold.

**How:** Two-point Helmert → PIL AFFINE inverse in `orient._register_fiducials`. Weak blobs skip.

**Hash:** `7f17ad8f4330a5dcac9b00184963090c9c5831be`

## Ballot face header and emoji (active)

**What:** `U` is a second line under the title. Official sequences are real glyphs, not tofu boxes.

**Why:** Kitchen print showed overlap and empty squares. Identifiers have to be readable in ink.

**How:** `layout._paint_chunks` stacks title then `u_note`; `render_style_page` uses Apple Color Emoji / Noto.

**Hash:** `f0dd7aed52829b925a20476561a48b12f61024ee`

## Kitchen camera test set (active)

**What:** The 12 printed sheets (10 issued + poison), scanned twice, ingest into `tests/harness/kitchen/` as camera PNGs.

**Why:** Occupancy fixtures are synthetic bubbles. Capture regression needs the Epson bytes.

**How:** `kitchen_set.write_kitchen_set`; `python3 scripts/ten_ballot.py ingest`; pytest skips until PNGs exist.

**Hash:** `23658ca1fe01e681bba937d645c6f05b76f4acb9`

## Canonical scrub on commit (active)

**What:** Every successful dual-scan commit stores a `scrub_from_wire` PNG and `ZTE.ImageSubstitution`. Stray ink stays on the original.

**Why:** Detection without a canonical replacement would publish margin sharpie or skip the public image.

**How:** `try_commit_pair` → `layout.scrub_from_wire`; `test_stray_marks` asserts cleaned has no stray.

**Hash:** `78c5ded1c44163ed84cb97ff903a72d777165ed7`

## Ballot reconciliation note (active)

**What:** Spec maps EAC/vendor ballot accounting (supplied = cast + spoiled + unused) onto ZTE’s three-way close.

**Why:** Existing systems reconcile against scanner public count. That is the number ZTE refuses.

**How:** [29-ballot-reconciliation.md](architecture/29-ballot-reconciliation.md); EAC canvass + VVSG 1.1.9 in REFERENCES.

**Hash:** `78c5ded1c44163ed84cb97ff903a72d777165ed7`

## Kitchen poison pack (active)

**What:** Print duplicate-`U` and bad-signature sheets as one pack. Capture records events and still commits boxes.

**Why:** Kitchen pile needs stuffed IDs and forged QRs without minting inventory. One-off atoms are tedious.

**How:** `poison.poison_pack`; `PrintPoisonBatch`; `qr_auth`; `tests/harness/test_poison_pack.py`.

**Hash:** `790999400d4025c9ca3903208e6a7f5c49730bb0`

## Stray marks (active)

**What:** Ink outside ovals, write-in crops, and the QR strip is `ZTE.StrayMarkEvent`. Dual-scan still commits boxes.

**Why:** Kitchen test includes a margin sharpie. Dust is not an election. Cropping the camera PNG is forbidden.

**How:** `services/capture/stray.py`; `CommitImagePair` / `ImageSet`; `tests/harness/test_stray_marks.py`. Floor 144 px.

**Hash:** `a5e03f85cfa107dea1b05e407e56067d6cb5935d`

## Sharpie occupancy (active)

**What:** An X or a light blob in the oval is `mark` at the 10% fill knob.

**Why:** The kitchen test is mixed sharpie, not filled-bubble fixtures.

**How:** `tests/harness/test_hand_marks.py` on `png_to_wire`.

**Hash:** `a491b2b7c94321b9c5fb0b8e7b813735a9d50490`

## Ten-ballot kitchen test path (active)

**What:** Print N issued sheets. Pair two scan passes by QR `U` even if the second pass is shuffled and upside down.

**Why:** Pierce’s home test: ten ballots, mixed sharpie fills, scan, shuffle, scan the wrong way. One camera, two passes.

**How:** `PrintIssuedBatch`; `PairScanPasses`; [TEN_BALLOT.md](demo/TEN_BALLOT.md); `scripts/ten_ballot.py print`.

**Hash:** `9146a361fded456a93010bb5f6c0c18c2a6e9669`

## Fiducial orientation (active)

**What:** Canonicalize a platen PNG so the square fiducial is upper-left.

**Why:** The ten-ballot test scans the same sheet right-way then backwards. That is still one `U`.

**How:** `services/capture/orient.py`; hooked from QR and WireBallot reads.

**Hash:** `f269204987b71b7fce45ad03bb8740a1ed8928c4`

## QR names the sheet (active)

**What:** Dual-scan reads `{U}/p{page}` (or the signed payload) off each PNG.

**Why:** A clerk-typed `U` is not camera evidence. The paper is.

**How:** `services/capture/qr_read.py` (OpenCV `QRCodeDetector`); `CommitImagePair` requires both cameras to see the same `U`.

**Hash:** `84fff9c8bed4a84ba56159c888dcb1dd66fc6d1e`

## Dual-scan WireBallot (active)

**What:** Two camera PNGs become mark/no-mark wires. Equal bits commit; mismatch is an event.

**Why:** Dust is not an election. Vote boxes are.

**How:** `services/capture/wire_read.py`; `CommitImagePair`; query `ImageSet`.

**Hash:** `ea47c46f57ef04e1551fba5fd810aea5fd7d070e`

## AirPrint + AirScan + lab hopper (active)

**What:** Letter PDF to IPP/AirPrint. eSCL ImagingDriver. Lab hopper permutes PNG feed order.

**Why:** Paper has to leave the laptop. Cameras are image-only. There is no precinct motor, so tests shuffle files.

**How:** `PrintIssuedSheet` / `ListPrinters`; `services/capture/` eSCL + `ShuffleLabHopper` / `ScanNext`. `ZTE_PRINT=cups`, `ZTE_ESCL_URL`.

**Hash:** `4e9c379a1597d24c36cb5e6b00482a0955d4b19f`

## Rebuild DuckDB from Fabric (active)

**What:** Boot projects a Fabric JSON export into voters, contests, proposals, published books, issued sheets.

**Why:** DuckDB is a cache. Wipe the file, keep the election. JSON import is the fast path.

**How:** `export_facts` + `read_json` in `services/registration/materialize.py`.

**Hash:** `ce49b1ce4a37e94d88f81a5b1d43e0b26b4c312e`

## Registration on Fabric (active)

**What:** Live registration HTTP dual-writes facts to the laptop peer. DuckDB remains the query cache.

**Why:** Point the clerk/public demo at Crypto Fairy ink without making DuckDB the ledger.

**How:** `ZTE_LEDGER=fabric` (uvicorn default) → `http://127.0.0.1:7474`. Tests: `create_app(":memory:")`.

**Hash:** `f08254ee8dc875d9756f51dfab309604f8ba65ed`

## Native Fabric lab (active)

**What:** 2.5.16 binaries on the laptop, JSON gateway, no Docker.

**Why:** Exercise `LedgerDriver` without Docker Desktop. Fairy dust is enrolled who/what/where ([The Crypto Fairy](https://zero-trust-elections.grok.me)), not the public jobs/paper story.

**How:** `./infra/fabric/native/up.sh` → `http://127.0.0.1:7474`.

**Hash:** `9650c5b72ecdb9bb64cd09982da463db41055598`

## GitHub Pages demo (active)

**What:** Gallery at [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/).

**Why:** Same stills, public URL on the twinforces Pages host.

**How:** `pages.yml` deploys `docs/demo` plus `zte-extensions.json` at `/schema/`.

**Hash:** `ca48a60f5417210ed2aa3d872b9ea7fa253e518a`

## Screenshot demo gallery (active)

**What:** Captured stills of `/`, `/official`, `/docs`, plus one issued letter.

**Why:** A browseable demo of current functionality. Not a live hosted poll.

**How:** [docs/demo/index.html](demo/index.html); seed with `python3 scripts/seed_demo.py`.

**Hash:** `fb296dc20545e620173f86c054d8c9d5990e61c5`

## Hand-count milestone at paper generation (active)

**What:** Official paper ballots are a complete count path. Digital scan/count is not a gate.

**Why:** Paper is ground truth. Once stock exists, humans can canvass.

**How:** Locked in CHOICES and [09](architecture/09-counting.md). PIV issue key still later. CUPS is `ZTE_PRINT=cups`.

**Hash:** `f6e23a5bbfceabfc791f04bebd8c46f0ee4e478c`

## Signed sheet QR (active)

**What:** Issued QR is Ed25519 over random U + page + style + geometry. Not a UUIDv7.

**Why:** Raw U is not authenticity. UUIDv7 in the QR still timestamps the paper.

**How:** `sheet_sign.py`; `IssueBallotSheet`; `BallotIssuePublicKey`. Demo key, not PIV.

**Hash:** `70103979ea868715d57e77e9d275724761a47832`

## Scrub from cached style (active)

**What:** Public ordinary image is the style page plus overlay `U` plus WireBallot occupancy. Not a camera crop.

**Why:** Print already cached the face. Replacing a marked sheet should stamp the same raster.

**How:** `scrub_from_wire`; `ZTE.ImageSubstitution.style_page_sha256`.

**Hash:** `29e4a8640c3c3be4478336d372c8cc738e16d9cc`

## Ballot U is random (active)

**What:** Printed sheet identity is UUIDv4. Layout rejects UUIDv7 as `U`.

**Why:** Version 7 embeds a timestamp. A photo of the QR would leak mint time.

**How:** `uuidv4`; `NextPrintedCode`; `printed_u_error`.

**Hash:** `ba238b93bf0bd831e034606cda5be466a5d997e5`

## Publish ballot definition and overlay print (active)

**What:** Cache the style page; layer QR and `U` at print. `PublishBallotDefinition` snapshots template geometry plus a YAML forest.

**Why:** Do not re-typeset every sheet. IDs are a layer. Official definition is a published book, not live-only paint.

**How:** `layout_style` / `stamp_book` / `cached_style_page`; query `PublishedBallotDefinition`; `GET /export/ballot-definition.yaml`.

**Hash:** `aa9309ccb745822a576c771dafd4bc7f013ab8e2`

## Public-domain test initiatives (active)

**What:** Shakespeare and public-domain poem bits as dummy measure titles. Generator covers offices plus initiatives.

**Why:** Test ballots need Yes/No races, not only candidates.

**How:** `test_ballots.arbitrary_test_ballot`; blank `DefineContest` for measures.

**Hash:** `fa622c5533c7b9427f45d25cfab414c277fdce5e`

## Comic-book clone names (active)

**What:** Elasticsearch-era superhero/villain list for unnamed clones.

**Why:** Fun distinctive labels. Not VRI. Not the official candidate catalog.

**How:** `clone_names.py`; `NextCloneName`; blank `DefineOption` name.

**Hash:** `19ca9f109f1584f5dbb3d6ab1dcd38bc632e8619`

## Wire-ballot fixture suite (active)

**What:** Occupancy PNGs for every shard of one style. Overvote expected-fail. No handwriting.

**Why:** Counters must pass the same boxes. Capture can wait.

**How:** `wire_fixtures.fixture_suite`; filled ovals in `layout.py`.

**Hash:** `3e000d30da4f9294c6c2c75707171db30c393472`

## Layout hints per precinct (active)

**What:** Ballot style keyed by precinct. Catalog contests plus per-style membership and hint overrides.

**Why:** Local initiatives change what fits on a sheet.

**How:** `AssignStyleContest`; `ListBallotStyles`; preview `precinct_id`.

**Hash:** `89d87e09ddc1d1e28c1d9236aaae491b2892afbe`

## Write-ins and layout hints (active)

**What:** Write-in occupancy oval and handwriting crop. Layout hints on the contest list.

**Why:** Do not read handwriting. Most write-ins wait for a later counting path. Humans hint page breaks and grouping.

**How:** `layout.py` `_with_write_ins` / `_pack_pages`; `/official` Allow write-in and sheet hints.

**Hash:** `fb6d1c84f57074c3e3dd03578347ec699bf798c5`

## Always paginate ballot faces (active)

**What:** Pack races onto each letter sheet, then continue. Book of faces, not one-page-or-reject.

**Why:** Paper is expensive. Overflow is the next page.

**How:** `_pack_pages`; `ZTE.BallotBook`; stacked clerk PNG.

**Hash:** `7626a8b682686f452b9bdcfee2d8c729cd885bf9`

## Election definition is gov clerk (active)

**What:** Ballot setup uses the government seat only. Immediately live. Not 3-of-5.

**Why:** Clerk typesetting is not a withholding channel. The roll is.

**How:** `_gov_clerk`; `gov_required` for other seats.

**Hash:** `bed747456620df6c1c9cc2560574d647f66920a3`

## Ballot face in contest admin (active)

**What:** Official console paints the list→grid letter beside contest/option admin.

**Why:** Definition and layout are one clerk loop.

**How:** `/preview/ballot.png`; `/official` img. Query GETs are `no-store`.

**Hash:** `ef6e56ccdaf3a89df8ce7f94c92bf0fbd361f711`

## Election-definition admin (active)

**What:** Clerk tools for contests, candidates, initiatives, propositions. Government seat. Preview list→grid.

**Why:** Ballot face is not the voter roll.

**How:** `DefineContest` / `DefineOption`; `/official` Ballot definition.

**Hash:** `f1ce275198bcd17f5669f2ff7b51ce1039cf09f5`

## List-to-grid layout slice (active)

**What:** Contest list → `ZTE.BallotFace` + 300 dpi PNG. QR of paper `U`. Square/circle fiducials.

**Why:** List-to-layout without Chromium. Candidates are not VRI.

**How:** `layout.py`; [07](architecture/07-ballot-production.md).

**Hash:** `54a3d1aa47eeafe88a5ebe5c10282371eaf059f2`

## List → grid ballot face (active)

**What:** Contest list becomes a standard-grid Ballot Definition. Legible layout; optional tweaks still emit `SelectionRegion`s.

**Why:** Design flexibility without Chromium owning geometry.

**How:** [07-ballot-production.md](architecture/07-ballot-production.md).

**Hash:** `7dd6f3d61b8bacff64e22e119abffa30e3d39f59`

## Sloppy one-per-group emoji (active)

**What:** Designer allow-list: one fully-qualified emoji per Unicode group. Tests on that rule. Example glyphs are not the blessed set.

**Why:** Smiles vs animals vs people is checkable. A perception study is not.

**How:** `services/ballot-production/emoji_designer.py`; [28](architecture/28-emoji-sequences.md).

**Hash:** `25d7345a437ddd89cf7796b68f8f69906a2f8b5b`

## Punt designer emoji tests (superseded)

**What:** Waited on a blessed catalog. Replaced by sloppy one-per-Unicode-group plus a labeled example list.

**Hash:** `db45f19339118c0d19725bd93341dfdbf4802a54`

## Demo is web-only (active)

**What:** Demo clients are `/` and `/official`. No native ACK stubs this slice.

**Why:** Web is enough to show the roll. Native remains the phone lock, not the demo.

**How:** [11-clients-mvvm.md](architecture/11-clients-mvvm.md).

**Hash:** `dac982c32a25f606098d4b4b288fb6f81510f0a0`

## Passkey placeholder stub (active)

**What:** Bind a platform passkey `credential_id` to an enrolled seat. Signatures not verified. Disclaimers on every response and on `/official`.

**Why:** Do not invent a writer protocol; do not confuse passkeys with PIV or mDL Digital Credentials.

**How:** `passkey_placeholder.py`; `/official` banner; [25-auth-piv.md](architecture/25-auth-piv.md).

**Hash:** `ab490ff008712e1455cea20c96f02cd28fc84ebb`

## Official console + OpenAPI docs (active)

**What:** Admin View for registration CQRS. Generate API docs from the YAML on every CI push.

**Why:** Tools for 3-of-5, not a clerk database. One spec.

**How:** `/official`; `scripts/generate_api_docs.py`; FastAPI `app.openapi` loads the YAML.

**Hash:** `42a3bf8ec9c642f52ac8d98f18df0dcdfdfa5857`

## Registration slice 2 (active)

**What:** Attack tests, public ACK web, Fabric 2.5.16 pin.

**Why:** Stay on the registration vertical. Capture is later.

**How:** pytest attack + VM + fabric mock; `clients/web`; `infra/fabric/VERSION`.

**Hash:** `7a551346b64fd03149f0999d03bc0d73e8e22dc1`

## Source footnotes (active)

**What:** Every NIST, VVSG, statute, FIPS, RFC, and scanner spec we name is linked.

**Why:** Footnotes are how a public election design stays checkable.

**How:** [docs/sources/REFERENCES.md](sources/REFERENCES.md).

**Hash:** `44119df50e5d7ab6164ca8e69b70b779c060f79b`

## Registration slice 1 (active)

**What:** Implement registration CQRS: FastAPI, DuckDB LedgerDriver fake, Python HTTP tests. No scanners.

**Why:** Roll mutations are the highest-value toxic-office target. Architect is closed.

**How:** `POST /commands/{name}`, `GET /queries/{name}`; 3-of-5 pending; frequencies public; ACK only.

**Hash:** `c13c951bd43bdeb4e7c391ce7a9bfcc6f3bcd984`

## AirScan / eSCL (moved)

See **AirPrint + AirScan + lab hopper** above. Dual-scan WireBallot agreement still later.

## Tie epsilon + distinctive emoji allow-list (active)

**What:** Tie epsilon is half the fill threshold. Official emoji list is distinctive glyphs only.

**Why:** No silent close picks. No squinting at smile vs frown.

**How:** [21](architecture/21-governance-knobs.md), [28](architecture/28-emoji-sequences.md); gist #15.

**Hash:** `fb2679addb796e1fb4c07999e2e394ff083ab334`

## Emoji sequence design goal (active)

**What:** Party + candidate + uniqueness slots. Designer rejects lookalikes.

**Why:** Official sequence is the public identifier. Shirt policing is not software.

**How:** [28-emoji-sequences.md](architecture/28-emoji-sequences.md); gist #13.

**Hash:** `7ba229bf779d6516bf46fc6c052fbc2d147a194a`

## Known red-team catalog (active)

**What:** Known attacks file. Lookalike / sole-office are IRL. Want harness tests per DETECTED row.

**Why:** Do not hunt code for a T-shirt or a captured warehouse. Do lock detection with tests.

**How:** [docs/RED_TEAM.md](RED_TEAM.md); gist #12.

**Hash:** `1865e44f554c207588021e93868af2aa545a7933`

## Door-count, NSA writers, scanner floor (active)

**What:** Apply human-factors clarifications; publish gist #10.

**Why:** Writers are hardware, not Fabric MSP. Reconciliation is bodies vs paper vs sheets. Qualification numbers let us fail a vendor. Remaining ORIGIN nouns were not product.

**How:** [19-wire-ballot.md](architecture/19-wire-ballot.md), [15-endorsement.md](architecture/15-endorsement.md), [27-government-decisions.md](architecture/27-government-decisions.md), gist `d99236e3…` #10.

**Hash:** `5da5971023bf92f5eaca68cfd1b561f2f94b519e`

## Gist #9 portable baseline (active)

**What:** Dual-scan (vote boxes), optional canary checksum branch, and mulligan-as-government-decision moved into the public gist.

**Why:** Anyone should be able to implement from the gist. DuckDB/Redis/YAML stay session-only.

**How:** gist `d99236e3…` DESIGN BASELINE 2026-12-15 #9; [sources/election-infrastructure-gist.md](sources/election-infrastructure-gist.md).

**Hash:** `b5b15812dbfb061187b4b108a196ce586570458a`

## Optional checksum + government decision list (active)

**What:** Canary checksum `E`+`U` is optional (default off). Collected government decisions in one note.

**Why:** Re-run, envelope size, RLA alpha, fill threshold, and checksum on/off are political. Implementers must not compile them.

**How:** [27-government-decisions.md](architecture/27-government-decisions.md).

**Hash:** `ec72e6c4d6d23a9034bda5cc4dc97aefa9722667`

## Mulligan, shufflers, two-part ballot id (active)

**What:** Mulligan is government; detection still names cheats and they still pay. Physical shufflers documented; virtual shufflers at count. Checksum id is SHA-256(envelope secret || paper unique).

**Why:** Auto-voiding a race is not the design. Hoppers are hardware. A booth photo of `U` must not be a digital inclusion proof.

**How:** [10-audit-ops.md](architecture/10-audit-ops.md), [26-shufflers.md](architecture/26-shufflers.md), [22-identity.md](architecture/22-identity.md).

## Reconcile gist and architecture (active)

**What:** First-name frequencies into the gist/BB/clients. Canaries back to precinct envelopes. Official auth is FIPS 201 PIV (token unlocks the key). Many implementations; REST+JSON required, gRPC optional later.

**Why:** Registration cannot start while the red-team baseline and the notes disagree. Physical metering matches the gist. YubiKey is not a Fabric product.

**How:** [23-canary-oracle.md](architecture/23-canary-oracle.md), [25-auth-piv.md](architecture/25-auth-piv.md), [04-cqrs.md](architecture/04-cqrs.md), [17-languages.md](architecture/17-languages.md), gist snapshot #8 locally.

## Election-rules gist provenance (active)

**What:** Document the GitHub gist that already held the zero-trust election baseline (2026-11-27 #7). ORIGIN-PROMPT never named it.

**Why:** Registration, soft-delete, public lastname frequencies, and detection-is-enough were not invented in the Grok session.

**How:** [sources/election-infrastructure-gist.md](sources/election-infrastructure-gist.md) plus a fetched snapshot.

## Canonical choices list (active)

**What:** One Why-first index of intentional design picks (DuckDB, languages, Redis, YAML, Fabric, NIST, endorsement, canaries, knobs, …).

**Why:** Posterity should not hunt 24 notes or the original prompt to learn what we refused (Postgres, NATS, RN/Flutter, XML-on-REST).

**How:** [architecture/CHOICES.md](architecture/CHOICES.md). Linked from README, 00, 14, ORIGIN-PROMPT.

**Hash:** `f83ce581798d15039ebde66b677de101808d027f`

## DuckDB local store (active)

**What:** Replace Postgres with DuckDB for local non-ledger working sets.

**Why:** Important facts are already on Fabric. A county-wide SQL server is overkill and extra ops.

**How:** [architecture/24-local-store.md](architecture/24-local-store.md). Compose no longer runs Postgres.

**Hash:** `037f4c658d4e771b40053978a266e0881d0712fb`

## ORIGIN-PROMPT (active)

**What:** Historical copy of the session-start Grok prompt plus a log of decisions that never got numbered architecture notes.

**Why:** Distilled invariants are easier to implement against; the original intent still needs a home so later-us does not "fix" RN/Flutter back in.

**How:** [ORIGIN-PROMPT.md](ORIGIN-PROMPT.md). Architecture notes remain the spec.

**Hash:** `131972d97c9a3e680c1fb087566a9f05666b8b3b`

## Canary coupons (active)

**What:** Party coupons (one key) plus Patriots virtual party (chaincode auto-sign). Intent ahead, check-in day-of.

**Why:** Citizens should not need a party bless. Auto-sign is a rule, not a hidden key.

**How:** [23-canary-oracle.md](architecture/23-canary-oracle.md).

**Hash:** `63dc0fb17c9b8ca449fbcfa1d9fbcc44e92f375c`

## Architect decisions lock-in (active)

**What:** Redis Streams; wire ballot; Fabric-as-first-impl; ACK-only personal view; Kotlin; pretty flow-style YAML on disk; UUIDv7 PKs (class+UUID pointer); governance knobs.

**Why:** Numbers that are political or empirical must not hide in code. YAML aliases are pointers, not an expansion bomb.

**How:** Notes 19–21, `ZTE.ElectionKnobs`.

**Hash:** `af958d842892662f6410a1588f01662a1a0f8b83`

## Architect skeleton (done)

**What:** Public `twinforces/zte` with NIST CDF-based contracts and sequences. No application implementation.

**Hash:** `284f745951bf785dc91e0f533f39eac3a1ef79eb`
