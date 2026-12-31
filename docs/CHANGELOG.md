# CHANGELOG

Long-term history. What / Why / How + git hash.

## 2026-12-31 — Leftover steal: hub, BOM, closed LAN, test deck, TDP

**What:** Role-filtered hub tiles. Public `SoftwareInventory` (3.2-D). Closed-LAN pytest (14.2-E). `GenerateTestDeck` issues ordinary sheets. Five TDP maps plus CDF/logs/barcodes. TA map gains pass / refuse / **dont_know** rows slurped from the 326-page VVSG.

**Why:** Steal vendor leftover jobs without becoming a VSTL. Exodus 20:7: do not swear we certified the book. 2026: AI can still slurp the gaps.

**How:** `deskAccess.js`; `software_bom.py`; `closed-lan.json`; `docs/tdp/`; expand `vvsg-2.0-ta.json`. `pytest tests/harness/test_closed_lan.py tests/harness/test_software_inventory.py tests/harness/test_generate_test_deck.py tests/harness/test_vvsg_2_0_ta.py`; `npm test` deskAccess.

**Hash:** `da7efca43e917bd6239bcdb43cd1797abde311e6`

## 2026-12-31 — VVSG 2.0 TA map and signed hash in glass

**What:** Test Assertions v1.4 map to pytest pass / na / refuse. Public `GET /queries/SignedHashValidation` paints TA3.2-E `report_sha256` on every clerk desk and the public board. Empty binary is Don't Know. Ops errors stay Graylog; COTS cameras stay image-only.

**Why:** Steal the vendor hash-check job without becoming a VSTL. Paper SI is in; cryptographic E2E receipts are refused. A Fujitsu will not speak GELF.

**How:** `docs/contracts/vvsg-2.0-ta.json`; `signed_hash.py`; OfficialShell panel; cite the 336-page VVSG 2.0 PDF and TA 1.4 without vendoring them. `pytest tests/harness/test_vvsg_2_0_ta.py tests/harness/test_signed_hash.py`.

**Hash:** `41bd917a7105ac2fb9d302efad0ad1f4aebc5edd`

## 2026-12-31 — Phase checklists as overlay data

**What:** Product JSON for five election-phase checklists. County overlay files add, hide, or replace items. Public `GET /queries/PhaseChecklists`. `CheckPhaseItem` records who claimed a tick. Clerk `/official/checklists`.

**Why:** Steal vendor phase books without forking the product. New Hampshire is data. A checked box is not the canvass.

**How:** `docs/contracts/phase-checklists.json` plus `overlays/phase-checklists-nh.json`; `checklists.py`; L&A hashes stay `LogicAndAccuracy`. `pytest tests/harness/test_phase_checklists.py`.

**Hash:** `b2e3decb06ff1802d35841efd637c9576ce37f47`

## 2026-12-28 — Named vouch on Go and Rust HTTP

**What:** Registration Go and Rust carry `vouched_by`, `may_enroll`, and `may_commands` on in-memory keys. Enroll, revoke, and HardwareKey queries match Python.

**Why:** FastAPI is the pytest host. Load-bearing CQRS HTTP is native. A subset on the card is not real until both binaries refuse the same way.

**How:** `http-go/vouch.go` and `http-rust/src/vouch.rs`; `command_not_granted` after the matrix cell; civic steal is `cannot_enroll`. `pytest tests/harness/test_registration_http_native.py`.

**Hash:** `6b092f2a14b28e74c27339c622302de2000f1962`

## 2026-12-28 — Named vouch instead of passkeys

**What:** `EnrollHardwareKey` records who vouched (`vouched_by`), which roles the child may enroll, and which commands they may issue. Clerks desk is a vouch form. Hub no longer binds passkeys.

**Why:** The office has to run, and Users/Groups/Roles suck. A named tree scales: Director blesses front desk to add voters; the ballot builder does not get that command. Hidden Trust Over IP vetting is a different problem.

**How:** `vouch.py`; matrix is the ceiling; subset on the key; party may enroll observers in a smaller map; revoke does not cascade. `pytest tests/harness/test_named_vouch.py`.

**Hash:** `0320279c752b0183a66324cbd4ca850312e8da8d`

## 2026-12-27 — Hardware inventory walk and public CM-8 report

**What:** Public `GET /queries/HardwareInventory` lists typed walks. `/official/hardware` collects product, serial, location, and a photo hash. Blank firmware is Don't Know. First walk stays disagreed until Accept.

**Why:** Integrity observers need the required equipment report. Clerks will not type it unless the leftover of running the election is the report. SNMP cannot read kitchen firmware.

**How:** `hardware_inventory.py` maps probes to VVSG 14.3-C / SP 800-53 CM-8 columns; `RecordObservedConfig` plus `png_sha256`; web desk uses the phone camera. No OCR. Not tote `CardInventory`.

**Hash:** `46361ff26a3d2cd930a33aed69bb25913df2c0df`

## 2026-12-26 — Command facts stamp browser and IP

**What:** Command HTTP stamps `client_ip` and `user_agent` on ledger facts. RecordHistory and `/official` history show From and Browser.

**Why:** The clerk glass is a box. Inventory of who clicked should include which browser spoke, not only which card.

**How:** `ledger.stamp_web` from the ASGI peer and User-Agent; JSON cannot set them; `X-Forwarded-For` is ignored; queries do not append. `pytest tests/harness/test_web_client_stamp.py`.

**Hash:** `af5212777a0b4271ef860d7c1cdeb147b63df888`

## 2026-12-26 — Config sign-off is a clerk button

**What:** `/official/config` shows **Accept this config** and **Refuse this config**. They POST `SignConfigChange`. Drift stays disagreed until a click.

**Why:** Sign-off is a person at a desk, not SNMP auto-heal and not a hidden command.

**How:** `ConfigDesk.jsx`; `RecordExpectedConfig` / `RecordObservedConfig` / `GET ConfigProbe`; buttons disabled unless `canSignOff`.

**Hash:** `0ab9647d142ed32d7c35b7bc638107e054c4c81b`

## 2026-12-26 — Config probe waits for a signed accept or refuse

**What:** Allowlisted host facts compared as a config probe. Drift is disagreement until an enrolled key signs accept or refuse.

**Why:** SNMP-shaped inventory is a second sight on boxes, not a voter oracle and not a silent CMDB. Unsigned firmware must not become the new truth.

**How:** `config_probe.py`; refuse keeps the old expected; accept promotes observed and keeps `previous_expected_sha256`. No live UDP. No SET.

**Hash:** `ca9ffb2d7bfa1e845460f6241b26017545c48c0f`

## 2026-12-26 — Demo header names no crypto ledger

**What:** Pages `/app/` banner is exactly `DEMO ENVIRONMENT ONLY (NO CRYPTO LEDGER)`.

**Why:** A hosted toy (Cursor Postgres, DuckDB cache) must not look like Fabric ink. Quiet clerk glass stays the product default; this chrome is the walkthrough.

**How:** `DEMO_ENVIRONMENT_HEADER` in `staticDemo.js`; `DemoBanner.jsx` paints it bold. Write alert stays `(this is just a demo)`.

**Hash:** `44091650b120d08b254b28b7c696b6bddb59b102`

## 2026-12-26 — Linux contracts harness and web peer

**What:** Ubuntu contracts jobs build C++ SHA-256 with libcrypto, paint Noto Color Emoji, and install the `react` peer beside the grumpy-react checkout.

**Why:** After collection and the sibling symlink, harness still had six fails (Darwin-only CommonCrypto, Arial vs DejaVu fill, a docstring containing "ocr") and web-viewmodel still missed `react` from `QueryFetcher.js`.

**How:** OpenSSL on non-Darwin `build.sh`; Noto 109px CBDT fallback; write-in comment spells "handwriting"; `npm install --prefix .ci/grumpy-react react`.

**Hash:** `d31d48c2d336e0da7b854c38475fa0d554bfcfbe`

## 2026-12-26 — Pin Fabric 2.5.17

**What:** Lab pin is Hyperledger Fabric 2.5.17. `infra/fabric/VERSION` is the single `fabric_version` string. consume-fabric uses Go 1.27.5.

**Why:** 2.5.16 binaries dinged on already-public Go stdlib / grpc / x/net. 2.5.17 (17 Dec 2026) rebuilds with Go 1.27.5 and gRPC 1.86. Stay on 2.5 LTS; do not float to 3.x.

**How:** New tarball sha256s in `fetch.sh`. Wipe `channel-artifacts/zte.block` on pin bump. Re-join consume-allow-fabric (binary scan clean).

**Hash:** `fb3778f33dd54bc6edd1fc44ed8baf9492df90ee`

## 2026-12-26 — Contracts CI collection and web sibling

**What:** Harness no longer dies collecting `test_virtual_election.py`. Web ViewModel CI checkouts `twinforces/grumpy-react` as the sibling `file:` path.

**Why:** `test_consume_cves.py` put `scripts/` on `sys.path`, so `import virtual_election` loaded the CLI wrapper. `npm test` could not resolve `grumpy-react` on GitHub.

**How:** Load `consume_cves.py` by path; CLI loads counting `virtual_election.py` by path; symlink `.ci/grumpy-react` to `../grumpy-react`.

**Hash:** `683e343559afa9bfa5c12304d32c60be98a4740e`

## 2026-12-26 — Consume pinned Fabric peer and source

**What:** `consume-fabric` job binary-scans Fabric 2.5.16 `peer`/`orderer` and source-scans `hyperledger/fabric` at that tag, then joins cve-terminator. Known hits listed in `consume-allow-fabric.txt`.

**Why:** The lab trusts that tarball. Join the pin; do not rewrite Hyperledger.

**How:** `fetch.sh` plus shallow clone `v$(VERSION)`; `consume_cves.py --skip-zte --binary --go-root`.

**Hash:** `c5950d6b6bac523e192a007987d72830c47f5c56`

## 2026-12-26 — Consume join on GitHub Actions

**What:** `consume.yml` runs lockfile scanners, joins `twinforces/cve-terminator`, fails on ids not in `docs/security/consume-allow.txt`. Harness Go is 1.26.12.

**Why:** The mill is retrieval. CI should join this tree every push, not reread NVD.

**How:** Sparse-checkout of `prompts/index.json`; `scripts/consume_cves.py`; Pillow and crate `time` deferred.

**Hash:** `425263314701b32e968f4d5f44678de4366d7959`

## 2026-12-26 — Consume-pass lockfile bumps

**What:** rustls 0.23.49, ring 0.17.14, serde_json 1.0.157 on ssl-platform (rustc 1.84). serde_json 1.0.157 on shuffle/agree/counters. Fabric grpc 1.83.2 and x/net 0.64.0. Go modules `go 1.26.12`.

**Why:** First cve-terminator join against ZTE. Known crate and grpc/`x/net` ranges, plus stdlib rows on 1.25.7.

**How:** Exact Cargo pins still avoid edition2024. `time` stays 0.3.36 (0.3.47 needs rustc 1.88). Pillow stays 13.0.0 (13.1.0 not on PyPI). No ImageMath in tree.

**Hash:** `7e2d56a0f11ca2e68e04e073480fab4859826e0a`

## 2026-12-25 — Rebuild Pages walkthrough

**What:** Rebuilt `docs/demo/app/` so Pages `/app/` includes the JSON shop-package export and later clerk glass. Writes still alert `(this is just a demo)`.

**Why:** The committed Vite bundle was one shop-package and three leftover slices behind live `clients/web`.

**How:** `./scripts/build_static_demo.sh`; hashed `index-D00GpiTF.js`.

**Hash:** `9f0ee21f7cc937eca68a8dd5e073ef4c79998556`

## 2026-12-25 — Printed BMD path is paper out

**What:** `IssueBallotSheet.printed_from` is `precinct`, `mail`, `bod`, or `bmd`. Same published Ballot Definition. `dre` is 400 `not_paper`.

**Why:** P2.11. Accessible marking is a printer of the style page, not a DRE that becomes the count.

**How:** `issued_sheets.printed_from`; `test_bmd_issue_is_paper_out`.

**Hash:** `d42baedeeea19a8b8cf55bea67741b1af241974e`

## 2026-12-25 — Ranked contests stay unreadable from oval fill

**What:** If a contest `VoteVariation` is `rcv`, the mark station class is unreadable. Oval fill is not a rank. Lane 2026 stays n-of-m. Not RCTab.

**Why:** P2.10. Oregon RCV is local, not the 2026 Lane general. Counting ranks from ovals would fake a method this election does not have.

**How:** `vote_variation_map` from contest boxes; Python/Go/Rust classify; `test_station_classes_overvote_undervote_nonvote`.

**Hash:** `89cd441cbdf266210a17d164f7c22162831090db`

## 2026-12-25 — Split precinct and rotation style hints

**What:** `AssignStyleContest` stores `rotation_index` and `split_of`. Layout rotates option order. `ListBallotStyles` copies the parent split.

**Why:** P2.9. ClearDesign contest rotation and precinct splits are style facts, not a second contest and not a scanner total.

**How:** `style_contests` columns; `_layout_contest` rotate; `test_style_rotation_and_split_hints`.

**Hash:** `d0ec354398e345c5aac9b3e411ddcec0d3c050e5`

## 2026-12-25 — Ballot Definition JSON shop package

**What:** `GET /export/ballot-definition.json` is `ZTE.BallotDefinitionShopPackage`: frozen book plus `json_sha256` / `yaml_sha256`. Clerk design desk downloads it. YAML forest stays authoring.

**Why:** P2.8. ClearCount BDF is a vendor file. The shop needs the published Ballot Definition as JSON, not EMS SQL.

**How:** `shop_package.py`; registration export; OpenAPI; `test_publish_ballot_definition_then_query`.

**Hash:** `c6fa4a44405d6f5df3c887ebf72a0802444c34e6`

## 2026-12-25 — Native capture oval fills

**What:** Go and Rust capture compute oval fill from the committed PNG. `GET /queries/MarginalMarkQueue` and `CloseContestGallery` classify kitchen light ticks as unreadable. Dual-scan still compares client `wire_a` / `wire_b`. Writes stay two-party occupancy.

**Why:** `/official/marks` was empty off Python. The mark station is a fill class, not a client number.

**How:** White empty (255) plus ellipse inset 6; `http-go/fills.go` + `marks.go`; `http-rust` `png` crate; `test_light_tick_native_is_unreadable`.

**Hash:** `47e4d11245ed349d7369b0defd3abcde863dd3f7`

## 2026-12-25 — Occupancy counter hashes on the public board

**What:** `GET /queries/SystemIdentification` includes each occupancy counter’s `source_sha256` and `binary_sha256` (null if that binary is not on the host). The public board paints “Which software.”

**Why:** P0.3 leftover. Names are not which binary counted. Cecile’s ClearCount 2.5.8 question is a hash, not a clerk memo.

**How:** `services/registration/system_id.py`; Go/Rust registration copies; public board `softwareFromIdentification`; Pages `/app/` fixture; still `39-public-software.png`.

**Hash:** `bbef13951f6feefecba4263b55e65bade04d08fe`

## 2026-12-25 — Clickable GitHub Pages walkthrough

**What:** Static Vite bundle at `/app/` on Pages. Canned GET queries. Any write (`POST`/`PUT`/…) `alert("(this is just a demo)")` and 403. Not a live election.

**Why:** Stills gallery cannot be clicked. Clerks and observers need a recording they can walk, without a running stack.

**How:** `VITE_STATIC_DEMO=1`; `clients/web/src/staticDemo.js`; `./scripts/build_static_demo.sh` → `docs/demo/app/`; Vite `base` `/zte/app/`; `objectSrc` for ballot PNGs.

**Hash:** `39a620532b2b4b1b2bf4d769db210376998ddefd`

## 2026-12-25 — Mark station, gallery, L&A, ten proofing reports

**What:** `GET /queries/MarginalMarkQueue` is the two-party mark station (overvote, undervote, unreadable, non-vote). `CloseContestGallery` lists every oval in a contest including non-votes. `LogicAndAccuracy` publishes occupancy-wire hashes (zero vs test deck). `ProofingReports` is ten named Ballot Definition checks. Clerk glass `/official/marks` and `/official/proofing`.

**Why:** EMS P1.4–P1.7. Lane pays for desks that classify marks and prove L&A with hashes, not a results tape or ninety proofing reports.

**How:** `ballot_review.classify_contests`; `inventory.logic_and_accuracy`; `proofing.py`; Python/Go/Rust; `test_marginal_marks.py` / `test_proofing_reports.py`; stills `35-official-marks.png`, `36-official-proofing.png`, `37-official-hub-marks.png`. Native fills still empty until those hosts compute oval fill.

**Hash:** `621ffd7a103a5b61ace2c664e932370b0e03e6f0`

## 2026-12-24 — Marginal-mark queue

**What:** Public `GET /queries/MarginalMarkQueue` lists committed sheets with oval fill within 0.05 of the knob. Empty and packed ovals stay off the queue. Two-party occupancy is still `RecordBallotInterpretation`.

**Why:** EMS P1.4. Dunes 1-vote races are light ticks, not scanner totals.

**How:** `ballot_review.marginal_mark_queue`; Inventory desk; `test_marginal_marks.py`. Native capture returns an empty queue until fills exist.

**Hash:** `7fdb95bcb7afe8ab55d2a0944258267bac3cc4a5`

## 2026-12-24 — Card inventory and two-party adjudication log

**What:** Public `GET /queries/CardInventory` groups committed sheets by tote, ScanStation, and pass with unique `U`s. Public `GET /queries/AdjudicationLog` keeps original occupancy, both readers, timestamps, and DETECTED splits. Same-party boards 409. Paper / camera PNG stay. Clerk desk `/official/inventory`.

**Why:** EMS P0.1–P0.2. ED-1044 remake vs on-screen change needs a log, not a scanner total.

**How:** `services/capture/inventory.py`; `ballot_review.py`; Python/Go/Rust; `tests/harness/test_card_inventory.py` / `test_adjudication_log.py`; stills `docs/demo/shots/33-official-inventory.png` and `34-official-hub-inventory.png`.

**Hash:** `3dac60329be868fb072b1900d223e5129c963bd9`

## 2026-12-24 — Public SystemIdentification query

**What:** Public `GET /queries/SystemIdentification` returns product ZTE, runtime, ledger, Fabric version or null, C++/Go/Rust counter names, and published `yaml_sha256` style hashes. No PIV.

**Why:** EMS P0.3. Observers should not need a BCC packet to know which software is counting.

**How:** `zte-cqrs.yaml`; registration Python/Go/Rust; `test_system_identification.py`; Lane Open Media search noted on [vendor-ems-lane.md](sources/vendor-ems-lane.md).

**Hash:** `0d9b08e925ce5df3d75227995a8cc72add66f071`

## 2026-12-24 — EMS work order ~$80k/year

**What:** Prioritized leftover on [vendor-ems-lane.md](sources/vendor-ems-lane.md): close/inventory/adjudication log first, then clerk EMS desk, then cert-shaped later.

**Why:** Lane already pays ClearVote maintenance in that band and still cannot answer box remakes or which binary counted.

**How:** P0–P3. Scanner totals still refused.

**Hash:** `9fb73519d06d56fc0a4d0d7287cdd22ecda8aa68`

## 2026-12-24 — Mine public Lane EMS manuals

**What:** [vendor-ems-lane.md](sources/vendor-ems-lane.md) names ClearVote/ES&S capabilities from EAC/Oregon/Lane PDFs. ClearCount **2.5.8** is the EAC-certified tabulator version.

**Why:** Feature-parity leftover needs vendor nouns (adjudication log, card inventory, vote visualization), not a copyrighted TDP dump.

**How:** Public test report, scope, Lane 2016/2022 memos, DS850 operator TOC, Cuyahoga survey extract. Operator-guide bodies still TDP-only.

**Hash:** `1802fa9f04694024c309664833492324a09ca248`

## 2026-12-24 — Glossary for gate and friends

**What:** [docs/GLOSSARY.md](GLOSSARY.md) defines **gate** (yes/no door, not the count) and the other tokens that 33 / 08 / 19 keep using.

**Why:** Stage mermaid and capture notes were unreadable without the session jargon.

**How:** How-to-read item 1; links from 00, CHOICES, 33, sequences README.

**Hash:** `713300317c63f91b0ac8b6473ec38db84b4e23b2`

## 2026-12-24 — Scan / Count / Canary / Audit mermaid

**What:** Overall flowchart plus one sequence per stage in [33](architecture/33-stages.md) and `docs/sequences/00` plus rewritten 03–07.

**Why:** Dual-scan-as-gate, overlay strip, retired test ballots, and counters-emit-JSON were spreading across notes. One map is easier to keep.

**How:** `00-overall-scan-count-canary-audit.mmd`; 03 canary, 04 kitchen fixtures, 05 scan gate, 06 triple emit, 07 RLA vs OccupancyWires.

**Hash:** `0e2e9bed6952eeeb6eb59fea3eaf549ebe4a5c00`

## 2026-12-24 — Dual-scan is only a gate

**What:** `CommitImagePair` still agrees two camera wires or `ScanDisagreement`. The published raster is `canonicalize_then_strip` of the camera PNG, not occupancy painted from that wire. Counters emit `WireBallot`.

**Why:** Capture's box agreement was becoming the canvass. Scanning ≠ counting.

**How:** `try_commit_pair`; CHOICES / 00 / 08 / 09 / 19; `test_stray_marks` public QR gone.

**Hash:** `71cb26d3345ee6bcd2cfd6b794570c974abe3057`

## 2026-12-24 — Strip overlay only after orient

**What:** `canonicalize_then_strip` white-outs QR/`U` on the published grid. Virtual-election counter PNGs use that. Stripping a crooked platen first still leaves `U`.

**Why:** Overlay boxes are style coordinates. A 10° feed puts the codes somewhere else.

**How:** `orient.canonicalize_then_strip`; `test_strip_after_orient_drops_u_keeps_marks`.

**Hash:** `944a8406af533d44bc277f71e4ccbf34e00a4a42`

## 2026-12-24 — Public occupancy has no QR; test ballots retired

**What:** Ordinary `scrub_from_wire` paints style plus ovals only. Same marks, same bytes. HTTP `CommitTestBallot` / `RevealTestBallot` are 410. Canary claim/reveal is unchanged.

**Why:** A QR on the published PNG is a phone index into marks. Identified test ballots were a second linkable path for lab scan+count; canaries already cover that.

**How:** `occupancy_book_png`; `test_scrub.py`; `test_ballots_retired`; CHOICES / 08 / 22 / 23.

**Hash:** `737e92d5130d0092c967ae6d8f3d4b822c458f76`

## 2026-12-24 — Party labels on a second line

**What:** Candidate affiliation prints under the name, always, like ClearVote. Same-line squeeze is gone.

**Why:** They put party on its own line so the name stays the scan target and fusion strings do not collide with the oval.

**How:** `_option_h` always adds `PARTY_LINE_H`; `test_type_hierarchy_and_party_labels`; Lane samples regenerated.

**Hash:** `9a8428a8cb5be43635444846746abf7004013733`

## 2026-12-24 — Join is off the ledger; throttle is not chaincode

**What:** `IssueBallotSheet` refuses `person_id` / `voter_id` (`join_on_ledger`). `IssuedSheet` stays `U` + precinct. HTTP `VoterSheetJoin` remains console detection only.

**Why:** A blockchain replicates facts. It cannot enforce a read quota. Putting voter→`U` on Fabric would be the dump.

**How:** `_validate_election_def`; `test_issue_ballot_sheet_must_not_name_a_voter`.

**Hash:** `d89fba4b51263b931f0f00fd7f9d5b9967d5f459`

## 2026-12-24 — Throttle the in-person voter↔U join

**What:** `GET /queries/VoterSheetJoin` returns person_id and printed_code for one key. Over `join_throttle_per_hour` (start 8) is 429 plus public `ZTE.JoinThrottleEvent`. ImageSet still has no person_id.

**Why:** Mail is already a receipt. In-person `U` is random at the door, so a toxic office outs someone only by joining voter→U and U→scan after the fact. Close needs that join for counts, not a dump.

**How:** `join_throttle.py`; `test_join_throttle.py`.

**Hash:** `e643e3cd87333abc8a60853b9a6ef24e5ccbc591`

## 2026-12-24 — Official ballot identity strip

**What:** Face header: Official ballot, jurisdiction, election date, page n/m. Lane demo fills Lane County / November 3, 2026 General Election.

**Why:** The vendor bulky header is an instrument label. Refusing it as bulk was a guess.

**How:** `_paint_chunks` identity labels; `test_identity_strip_is_style_ink_above_contests`; Lane samples regenerated.

**Hash:** `23249902b6d71d72b6cf88ebe9ee01a5c57ae6f1`

## 2026-12-24 — Type ladder, section bands, party labels

**What:** Sheet title 48, section 40 Bold, office 36 Bold, candidates 36, Vote-for and party 32. Gap under the office title before Vote-for. Group bars from catalog section, not "Lane". Fusion party strings on the face. Dunes is two letter faces.

**Why:** Feature parity with the readable parts of Multnomah ClearVote, plus the whitespace they skipped between office and Vote-for.

**How:** `ballot_group`; `VOTE_FOR_GAP`; option `party`; Lane samples regenerated.

**Hash:** `75ee4e075b5ecc59a17aad990ef0602c77937ef1`

## 2026-12-24 — Minimum type, Bold roles, gray headers

**What:** Wrap contest titles at 32 px (~8 pt). Do not shrink. Bold contest and group titles, smaller Vote-for, body options. Gray filled bars with black type instead of white on solid black.

**Why:** The last Dunes race was micro type. Reverse type on a black bar is harder to read than ClearVote's size/weight mix, even when they use that mix poorly.

**How:** `layout.py` `_header_h`, `MIN_FONT_PX`, `HEADER_FILL`; Lane samples regenerated.

**Hash:** `aa804e39ae64b36f41c6854a370e7f72b823630d`

## 2026-12-24 — Instruction rail, group bars, header gap

**What:** Left "Instructions to voters" rail, filled contest-type group bars, and a gap so the first oval is not on the header. Two contest columns. Lane still one face.

**Why:** ClearVote's how-to column and section groupings are the readable parts of a three-column face. First-candidate-kisses-header was a packing miss.

**How:** `RAIL_W` / `_instruction_rail`; `group_boxes`; `HEADER_GAP`; samples regenerated.

**Hash:** `6c6fe09f2dc5ab762b2fe02b273c8ade97f0b639`

## 2026-12-24 — Boxed contests and header blocks

**What:** Each race is a boxed contest with a filled header bar (white type). Two columns and two fiducials stay. Not Multnomah's three columns, fat instruction rail, duplex default, or extra registration marks.

**Why:** The ClearVote race box and header block are the part that reads. The rest of that specimen is paper and mark noise.

**How:** `layout.contest_boxes`; `render_style_page` fills the header then strokes the box; warp mask includes the outlines; Lane samples regenerated.

**Hash:** `9ef2d49441708f7f3d5176b2dbdadd79489d59f6`

## 2026-12-24 — Two-column ballots and column_break

**What:** Packer fills left contest column, then right, then the next sheet. Designer `column_break` starts the right column. Lane demo stamps it on the first city race. All four November styles fit on one letter face.

**Why:** Oregon how-to sheets and Multnomah ClearVote samples already use two contest columns. The dual-QR footer pinched Oakridge onto page 2; columns get that paper back. Designers must place column breaks — greedy fill is not a page-design app.

**How:** `layout._pack_pages` / `col_x`; contest and style_contest `column_break`; Create desk checkbox; `COLUMN_BREAK_NEEDLES` in the Lane stamp.

**Hash:** `ac0a6acd311c0db6e72d4d6779be396484b1be74`

## 2026-12-24 — Stamp emoji only on similar names

**What:** `stamp_designer_fields` leaves sequences empty unless two options in the same contest have similar names. Lane and municipal samples regenerated without party glyphs on distinct names.

**Why:** Designer already allowed omit. Catalog stamp still painted 🐴/🍎 on every oval, so the gallery lied.

**How:** `names_are_similar` before `take`; `test_stamp_sequences_only_when_names_are_similar`.

**Hash:** `f4002e8f0f5e5854d9ab962b4d36d0d5c3d75110`

## 2026-12-24 — Style form code

**What:** Center-bottom style ink: precinct/page text plus a Data Matrix of `style_id/p{page}`. Issued `U` QRs stay overlay at UR and LL. Samples regenerated.

**Why:** Inkjet and collator need a plate identity that does not walk with the second pass. `U` names the sheet; the form code names the shell.

**How:** `layout._form_code` / pystrich ECC200; not in `overlay_rects`; stamp keeps the style payload.

**Hash:** `eeb999b05f0cdacc82cc9fb14d7891e95b5608e2`

## 2026-12-24 — Dual QR UR and LL

**What:** Same overlay payload in the upper-right and lower-left. White-out of UR still names `U` from LL. Painted samples regenerated. Oakridge spilled to a second page.

**Why:** Damage redundancy on the anti-fiducial diagonal. Dual QR is not a skew fix (both walk together). The footer is the paper cost; two contest columns are the later packer. Lane E-019 is a catalog listing; Oregon how-to sheets already draw two columns.

**How:** `layout._qr_box` / `face_barcodes`; footer `CONTENT_BOTTOM`; `qr_read` tries each crop then `detectAndDecodeMulti`. Kitchen platen `book.json` unchanged.

**Hash:** `761944db1d78987857ebd23ab4fd9053f7117b6f`

## 2026-12-24 — UR QR survives 5 mm

**What:** 5 mm overlay walk from the upper-right QR still decodes `U` in ±x and ±y.

**Why:** The old 5 mm fail was the UL seat walking into title ink, not millimetres.

**How:** `test_print_layers.py` asserts read + marks; no longer treats 5 mm as maybe-unreadable.

**Hash:** `8645edb784defea4143efafa804158a80bc16960`

## 2026-12-23 — QR upper-right

**What:** Sheet QR moved from beside the UL square to the upper-right. Painted demo and disagreement PNGs regenerated.

**Why:** Ovals live on the left. A few millimetres of second-pass walk from UR should not land on a bubble.

**How:** `barcode.x = WIDTH - MARGIN - BARCODE_H`; title `header_x` after the square. Kitchen camera `book.json` unchanged.

**Hash:** `6fae120aa5552cb47271bc8dc8fade26a63bbd64`

## 2026-12-23 — Style PDF and overlay PDF

**What:** Shop files are a cached-style PDF and a variable-data overlay PDF. Kitchen IPP still prints the composite. Harness walks overlay millimetres, rotation, and scale.

**Why:** Offset-plus-inkjet (or two RIP stamps) will walk. Capture already masks `overlay_rects`. 5 mm in x loses QR; ovals still read. QR on an oval is DETECTED fill.

**How:** `layout.paint_style_pdf` / `paint_overlay_pdf` / `compose_print_layers`; preview GETs; [07](architecture/07-ballot-production.md).

**Hash:** `acc65af5df3dd1ee6afc59c386e2e18d3f3e3cb8`

## 2026-12-23 — Gist #18 similar-name emoji

**What:** Public gist DESIGN BASELINE **#18**. Emoji only on similar names. Fake Dan Sullivan is designer-reject and double embarrassing. Small allow-list.

**Why:** Portable rules must match the desk. Glyphs on every oval were overkill. Scan still uses ovals.

**How:** gist `d99236e3da06118ee14506f6979997e5` Elections.md; snapshot [election-infrastructure-gist-raw.md](../sources/election-infrastructure-gist-raw.md).

**Hash:** `5f9c86626aeeee25950ada11101106f0352d12d8`

## 2026-12-23 — Emoji only for similar names

**What:** Official emoji sequences are required only when names in a contest are similar. Distinct names may omit them. Print note: unique `U` is variable-data overlay, not a unique typeset.

**Why:** Glyphs on every oval were overkill. Fake Dan Sullivan is the case. QR-coded ballots are already how VBM shops print.

**How:** `names_are_similar` / `need_sequence`; empty `DefineOption.sequence` allowed; [28](architecture/28-emoji-sequences.md); [07](architecture/07-ballot-production.md) VDP paragraph.

**Hash:** `d515134898d0911a8ec10c3871b9668ef6ab068e`

## 2026-12-23 — Write-in cure, disagreement images, fill knob

**What:** Kitchen PNGs that dual-scan disagree. Cure desk fill-threshold slider on hand marks. Write-in cure types names with autocomplete from prior typed names.

**Why:** Cameras persist disagreement faces. Light ticks are a knob, not OCR. Write-in names are humans typing.

**How:** `hand_marks.py`; `RecordWriteInCure`; `WriteInNameHints`; `/official/cure`. Review clip `docs/demo/shots/cure-desk.mp4` (untracked).

**Hash:** `07f2ca9928b1e204434996398e7e26374011d1ea`

## 2026-12-22 — Ballot review and counter uncountable

**What:** `/official/cure` shows the right-way-up ballot PNG. Each reviewer records independent marks. Staff may contact the voter. Uncountable is `counter_disagreement`, not a camera reject.

**Why:** Scanners always succeed. Counters are what cannot commit. Cure is a human interpretation desk, not OCR.

**How:** `BallotReviewQueue`; `RecordBallotInterpretation`; `RecordVoterContact`; counting `UncountableSheets`.

**Hash:** `a5f67b375e48344ac717a420c9460656c5ec8f75`

## 2026-12-22 — Uncountable sheets are inventory

**What:** Dual-scan mismatch and clerk-labeled torn/unreadable sheets are `ZTE.UncountableSheet`. Close `sheets.uncountable`. Cure desk lists them.

**Why:** Cameras will not read 100%. A silent no-commit looks like a miss.

**How:** `RecordUncountableSheet`; `UncountableSheets`; auto-note on `CommitImagePair` 409.

**Hash:** `3634d2fe58e55e9935bd668315d78c2cff8c39a3`

## 2026-12-22 — Envelope review and cure desk

**What:** Mail count waits for envelope accept. T1 match is one official. Mismatch needs two keys from two parties. Then 21-day cure. `/official/cure`.

**Why:** Official dual-control is signature review (Oregon VBM / ORS 254.431), not NVRA 3-of-5.

**How:** `ZTE.CurePolicy`; capture `RecordSignatureReview` and kin; Python gate on `RecordMailCounted`. Native mail count not gated yet.

**Hash:** `b0aa98cf8d3c9f928787dc860ccbec9caf588018`

## 2026-12-22 — Ballot allow-list from grok.com

**What:** Lab `SLOPPY_EXAMPLE_ALLOW_LIST` is the grok.com practical disambiguation set. CommandMatrix legend stays ⏳✅🏛️🚫.

**Why:** Those glyphs are ballot occupancy marks, not clerk-table codes. Hourglass/check/building/prohibit on the matrix were fine.

**How:** `emoji_designer.py` / `optionSequence.js`; 🐴 Democrat donkey stand-in, 🐘 Republican; smileys still cannot share a list.

**Hash:** `cc8b1c2d5c18fd7f2d9729accab93b5dbd3bd0f9`

## 2026-12-22 — CommandMatrix grok.com glyphs

**What:** Legend is 🧩 pending, 🔑 live, 🏠 gov, ⬛ refuse. Wire cells stay English.

**Why:** Hourglass/check/building/prohibit were too similar on the clerk grid. grok.com practical disambiguation set is high contrast.

**How:** `command-matrix.json` legend; clerks table and pendingLabel fallbacks; 15-endorsement.

**Hash:** `2ca275da4210eebca8c05fe01a4e12602c3e4525`

## 2026-12-20 — Party cannot register a voter

**What:** Role `party` is 🚫 on `RegisterVoter` / `SoftDeleteVoter`. They still `EndorsePending`. External oracle is an untrusted feed, not USG truth.

**Why:** NVRA registration is the official. Parties do not challenge an application by proposing it. Blue states already use SSA for dead/alive without treating the USG as honest.

**How:** Drop party from `pending_roll`; 15-endorsement.

**Hash:** `c0b09ccb7a0e44fe41a6693c1005e838d7ecd65f`

## 2026-12-20 — Internal vs external oracle, emoji legend

**What:** Split `internal_oracle` and `external_oracle`. CommandMatrix legend is ⏳✅🏛️🚫. Clerks desk paints the grouped table. 15 names EAC/NVRA jobs vs ZTE inventions.

**Why:** One `oracle` mixed the office list desk with SSA/test-ballot feeds. pending/live/gov/refuse were too subtle on a grid.

**How:** `oracle` aliases internal; test ballots are external-only; `cells_emoji` on the query.

**Hash:** `4510e67996c813d0f06e553d2e1da2fbabbc1fae`

## 2026-12-20 — Officialdom vs edge roles

**What:** Government roles share one allow-list. Precinct, party, canary, and observer are the outsiders.

**Why:** The first matrix refused oracle/endorser/auditor as if they were not the office. Mostly everyone in government may issue the command; seats still gate typesetting.

**How:** `officialdom` in `command-matrix.json`; outsiders fail closed unless listed; `party` may propose pending roll.

**Hash:** `d0ff2249b8fc29423e3b6840b0477a8b8ec3ae8d`

## 2026-12-20 — Role × command matrix

**What:** Published `command-matrix.json` plus `GET /queries/CommandMatrix`. Pending roll uses EndorsementPolicy m/n. Observer role is refused. Clerk copy reads the query instead of saying 3 of 5.

**Why:** The matrix was architecture text while handlers still compiled M=3 and the UI still said 3-of-5.

**How:** `command_matrix.py`; Go/Rust load the same JSON; `unauthorized_role`; lab copy `pendingLabel`.

**Hash:** `f724be6930b408671a79e1e16aebd8e628ab5f5f`

## 2026-12-19 — Register picker, correction, event log

**What:** Register picks a precinct and a live voter from catalog popups. Propose correction is one button on the add form (remove plus add). Catalog searches the NIST election event log.

**Why:** From-scratch film still pasted a precinct UUID. Correction lived on a second card. Event log was the list left off the picker.

**How:** `RelationPopup` on `RegisterVoter.precinct_id` and `ListVoters`; `ElectionEvent` schema on `ElectionEventLog`.

**Hash:** `c147794fca0562a46ad397db44cae519cb66ea81`

## 2026-12-19 — Create sequences and pending endorse

**What:** Queue option assigns the next unused two-glyph sequence. Pending inbox hides Endorse after this seat already signed.

**Why:** From-scratch Create reused 🦊💀 on every candidate, so Design layout_rejected. Endorse as party-a stayed on the first row, so 3-of-5 never left Iron Man.

**How:** `optionSequence.js`; `seatAlreadySigned` on PendingInbox.

**Hash:** `9f6fde6ffc77feaa04cc8971bd7b222eabd1448e`

## 2026-12-19 — Default why ends with for testing

**What:** Desk why defaults are the action plus “for testing”. Custom why still sticks. Seed Lane stamps the same copy on ballot and roll commands.

**Why:** Lab trails must not look like a live canvass.

**How:** `defaultWhy`; `seed_lane_election.py` `CommandMeta.why`.

**Hash:** `7840d6e280027b06cfd47522441b4be91ba545ef`

## 2026-12-19 — Official who / what / why bar

**What:** Official console shows who and what as read-only under the nav. Why is editable, defaults from the desk, and sticks for the session. Commands stamp that why on facts.

**Why:** Record history had a why column with nothing to type.

**How:** `OfficialShell` audit bar; `CommandMeta.why`; `ledger.stamp_why`.

**Hash:** `35cb887e20858024104605e715e608174cdc3a6b`

## 2026-12-19 — Catalog search/inspect for roll and devices

**What:** Catalog picker includes voter, hardware key, pending proposal, printer, capture, and published ballot. Those rows are inspect-only. `ListVoters` and `ListPublishedBallotDefinitions` are official GETs. Vite sends `ListCaptures` to capture :8001.

**Why:** Definition objects were browsable. The roll, clerks, hopper, and published faces were still one-off desks.

**How:** Registration handlers; OpenAPI enum; `schemaCatalog.js` GET-only schemas; `SchemaBrowser` hides Edit when there is no Command.

**Hash:** `c70dee803abd0b63c9718b308bf3d8cca0b7728e`

## 2026-12-19 — Ballot design is a catalog schema

**What:** Catalog lists precinct styles with contest counts. Pencil copies onto BallotFormat. Save is `PublishBallotDefinition`. Empty lists say the ledger has no rows yet.

**Why:** Ballot style showed `party_id` which is not on the list. Office/header empty lists looked like a bug.

**How:** `PublishBallotDefinition` model; `BallotDesign` schema; `ListBallotStyles` columns.

**Hash:** `22936fdb51f03f468977ca37a2ada1194cc5723c`

## 2026-12-19 — Catalog desk for every schema object

**What:** `/official/schema` is SchemaBrowser over party, contest, option, unit, office, administration, location, header, coalition, party registration, and ballot style.

**Why:** Create stays the graph Submit. Catalog is search / inspect / leaf Define.

**How:** `schemaCatalog.js`; `SchemaDesk.jsx`; generated models for Office and the rest.

**Hash:** `ffb75f1b76fe9b078a23bc68e1cd3c0e26683283`

## 2026-12-19 — Command POST flushes the query cache

**What:** `postCommand` calls `flushOnWrite("POST")` before the fetch.

**Why:** Catalog TTL must not outlive a Command. QueryGate does not subscribe.

**How:** `officialApi.js`; `docs/clients/kvc.md`.

**Hash:** `4a52750cb42a250b53c1b4b1ebd832d6a49d2ea4`

## 2026-12-19 — Create party and unit use EditForm

**What:** Party catalog and reporting-unit forms are the inspector layout with KvcFields.

**Why:** List, inspect, and edit share one key list.

**How:** CreateDesk `EditForm`; pencil still `pickKeyPaths`.

**Hash:** `94637ec3274a3faa0fa1fe6875b4b416ab219d60`

## 2026-12-19 — Register lookup is a vertical table

**What:** Find-and-correct shows the record as `VerticalTable` key paths with explicit titles.

**Why:** An id plus a key list is an inspector. Labels are written, not guessed from `precinct_id`.

**How:** `RegisterDesk.jsx` RECORD_PATHS; grumpy-react `VerticalTable`.

**Hash:** `6b3c95503d255061e333d50d2344bf73e3d35f1c`

## 2026-12-19 — To-one fields name their list GET

**What:** Register ListReportingUnits, ListParties, ListContests, ListBallotStyles. Clerk FooId fields store `request`. Create popups look the name up.

**Why:** Every to-one relationship gets a request name ahead of time, not a one-off `{ name: "List…" }` in JSX.

**How:** `clients/web/src/requestRepo.js`; `clerkModels.js`; CreateDesk RelationPopup; `npm test` clerk models.

**Hash:** `e35fbcfb09798fb56c92fccc94a35d58244c0679`

## 2026-12-19 — Duplicate clerk list needs are zero cost

**What:** A second Create popup (or Design table) that needs the same list does not pay a GET. Clerk widgets stay pluggable.

**Why:** Threading catalog arrays from Official into every field is how the desk stops composing.

**How:** `docs/clients/kvc.md`; architecture clients note.

**Hash:** `54a389c7bc384a35570977a771b137dbe677a255`

## 2026-12-19 — QueryGate maps clerk views onto data needs

**What:** Clerk docs state that wrapping a desk or popup in QueryGate turns layout into a data dependency tree.

**Why:** The wrap is easy to read as a spinner. The point is the tree of list GETs, coalesced by the request manager.

**How:** `docs/clients/kvc.md`; `docs/architecture/11-clients-mvvm.md`.

**Hash:** `3f29c993637e188eb10f0018539b2d114f02de50`

## 2026-12-19 — Clerk lists go through QueryGate

**What:** Create popups pass `requests` so QueryGate wraps each picker. Register, clerks, and record history use `useQuery` instead of a desk `getQuery` cache.

**Why:** Ledger rows were a second cache on the desk, and list GETs skipped the request manager.

**How:** `CreateDesk.jsx` RelationPopup `requests`; Register / Clerks / RecordHistory `useQuery`.

**Hash:** `2e31547c2a76d54acff37578c2702283279543be`

## 2026-12-19 — Catalog bursts use the request manager

**What:** Create always `useQueries` the three lists. Official injects `getQuery` with no gov fallback and no 401 retry. Seat header still required.

**Why:** Duplicate catalog GETs were a cache/request-manager job, not a desk loop.

**How:** `Official.jsx` QueryGate element children; `CreateDesk.jsx`; `officialApi.js` one fetch.

**Hash:** `2582ca50c85ee1ca8e7dc4bf772c8dea81947e26`

## 2026-12-19 — Official queries always send the seat header

**What:** Clerk `getQuery` refuses a missing actor, sets `X-ZTE-Actor-Key-Id` on a Headers object, and retries a 401 once. Official fetch binds `gov` if the seat is blank.

**Why:** Create opened with “official query needs X-ZTE-Actor-Key-Id” when a list GET went out without a seat, or DuckDB rejected a parallel catalog burst.

**How:** `officialApi.js`; Official `fetchOfficialQuery`; Create precinct style starts empty.

**Hash:** `ac3801e47e28940dc43bb89dae6b740fe5073887`

## 2026-12-19 — Create desk relation popups

**What:** Election district, precinct style, contest, party, and closed-primary party are catalog overlays. Queued reporting units get an id so a draft can be pointed at in the same Submit.

**Why:** NIST to-one is FooId. A text box or an enum of abbreviations is not a picker.

**How:** grumpy-react `RelationPopup`; CreateDesk rows = ledger + drafts; `DefineReportingUnit` body keeps `id`.

**Hash:** `d01c9ad3df5ac87bcfb178892be8b9e8e46e716a`

## 2026-12-19 — Drop product-origin names from public docs

**What:** Remove SkyControl and Skyport names from clerk docs, comments, and tests.

**Why:** Public ZTE and grumpy-react should not advertise another product.

**How:** CHANGELOG/RECENTGOALS, architecture notes, clients/web README, kvc.md, clerkModels, gen_web_models.py.

**Hash:** `117c461c9773d8a6177df6368447d866d10b5b86`

## 2026-12-19 — Clerk web uses grumpy-react

**What:** Create and Design import KVC, DataTable, QueryGate, and the TTL cache from the sibling `grumpy-react` package. ZTE keeps generated + clerk models only.

**Why:** The smart-table and shared-list kit is generally useful. Parking it inside the election repo hid it.

**How:** `file:../../../grumpy-react`; `QueryFetcherProvider` around official desks; deleted the copied `src/kvc` helpers.

**Hash:** `37e03937b92d9ca18a84d7e3d21094bf24432eb2`

## 2026-12-19 — TableHelper key paths and QueryGate

**What:** DataTable builds from a list of key paths plus a pencil column. QueryGate wraps Create and Design so ListContests and ListReportingUnits (precincts) share one TTL cache.

**Why:** “Give me a smart table from these paths” and wrap the widgets that need a list so the UI stays fresh without repeating “give me the precincts.”

**How:** `tableHelper.js` `columnsFromKeyPaths` / `pickKeyPaths`; DataTable `keyPaths` + ✎ working copy (not SQL update / hard-delete); `QueryGate` + `useQueries`; Design precinct table; Create party/unit pencils.

**Hash:** `632b3d8582e9195d7908ef3126fee0397486e6bf`

## 2026-12-19 — Create desk shows query errors

**What:** Create desk prints ListContests fetch errors instead of a blank “No accepted contests”.

**Why:** A 401 or proxy miss looked like an empty catalog. Lane was on the ledger and still looked missing.

**How:** `contestsQ.error` on the left column.

**Hash:** `3874af9d1e405f6021a8e6baadeb16c0c8a00449`

## 2026-12-19 — Create desk fields all KvcField

**What:** Contest, option, and precinct-style boxes on Create desk use the same KVC models as party and unit (labels, help, info, errors). Generated types cover DefineContest extras, DefineOption, and AssignStyleContest.

**Why:** Remaining raw inputs skipped field help and the generation gap.

**How:** `clerkModels.js` field copy; Create desk `contestModel` / `optionModel` / `styleModel`; KvcField `action` for poem line and clone name.

**Hash:** `bdc6e3ff191fc7bd92fa2021c2f1104a9491e3d2`

## 2026-12-19 — Generation gap and typed form fields

**What:** `generatedModels.js` is only names, enums, and wire types. Clerk labels, placeholders, subText, and info live in `clerkModels.js`. KvcField shows required star, info toggle, help, and human validation errors after blur.

**Why:** Regenerating from OpenAPI must not wipe clerk copy. Codes like `required` are not form fields.

**How:** `scripts/gen_web_models.py` writes `GENERATED_MODELS`; `mergeModels`; UIType getters; Create desk imports `clerkModels.js`.

**Hash:** `3b70a7d62e7aef90b6766fc631454f80d8c54b8e`

## 2026-12-19 — Commands are transactions; clerk KVC port

**What:** Table stake: every Command is preflight-then-all-or-none. Nested Submit shares the outer POST tx. Create desk uses KVC fields, enum types, TTL `useQuery`, and DataTable. `generatedModels.js` from OpenAPI + NIST kinds.

**Why:** Call 1, call 2, call 3 is still wrong for any C. Dumb form types and a shared list cache belong in the UI kit, not a one-off desk.

**How:** `ledger.begin_tx` depth; FastAPI command middleware; `clients/web/src/kvc/`; `scripts/gen_web_models.py`.

**Hash:** `34575c83e412f87cd195bd57acdf32abc668f217`

## 2026-12-19 — SubmitElectionDefinition graph write

**What:** `SubmitElectionDefinition` accepts parties, contests (nested options and precincts), options, and reporting units in one POST. Preflight includes intra-payload pointers. DuckDB transaction; Fabric ink waits for commit. Create desk queues form fields and Submits once.

**Why:** Successive leaf POSTs leave a half-written catalog when the third call fails or the clerk closes the laptop. A ledger cannot quietly unwrite.

**How:** `services/registration/election_graph.py`; `POST /commands/SubmitElectionDefinition`; `tests/harness/test_election_graph.py`.

**Hash:** `9d2f8118d9f4599d5c3f670de41fa1512c680317`

## 2026-12-19 — Lane 2026 page stills

**What:** Capture the nested Lane gallery (hub, November precincts and catalog, May places, May catalog, Eugene nest). Stills on implementation.html.

**Why:** The structure only reads if someone can see a place page and a party-split catalog, not 196 letter scans.

**How:** `docs/demo/shots/26-lane-hub.png` … `32-lane-pe26-eugene.png`; Chrome headless against `python3 -m http.server` in `docs/demo`.

**Hash:** `c04bbb33fea863ac449c116562757a351ff1ff21`

## 2026-12-19 — Lane ballots nested by place and party

**What:** Pages hub links into `docs/demo/lane/` (election → precinct → party). Create desk groups contests the same way. Design desk paints one face (`page`) and accepts `party_id`.

**Why:** A 196-contest primary must not render as one contact sheet.

**How:** `lane_gallery.py`; `groupContests.js`; `pytest tests/harness/test_lane_gallery.py`; `npm test` groupContests.

**Hash:** `466b3d36f04b9e42817f1760db271181cec78cb0`

## 2026-12-19 — Lane County 2026 primary and general catalog tests

**What:** Vendored May 19 2026 Lane E-019 proof (196 contests, 404 filed). Closed-primary layout filter on `PrimaryPartyIds`. November general stays one mixed-party US Senate contest.

**Why:** Oregon primaries are closed. A test suite that only rebuilt the general would miss the party split.

**How:** `PE26_E_019.pdf`; `lane_county_proof.parse_lane_county_primary`; `contest_visible_to_party`; query `party_id` on BallotFacePreview; `pytest tests/harness/test_lane_county_primary.py tests/harness/test_lane_county_proof.py tests/harness/test_lane_county_designer.py`.

**Hash:** `762b02b55bd6460ff5428569caa81fdd04feee1f`

## 2026-12-19 — Canonical addresses and NIST page stills

**What:** Parallel Address / Geocoding rows (canonical string, unrounded lat/long, colocator grid, master_id uses). Inventory of published election schemas. Screenshots of the NIST type pages.

**Why:** Humility: ZTE is a superset of known schemas unless we refuse. Rounding the stored point loses fraud work. 0.0001° is a string join, not the coordinate.

**How:** `services/registration/address.py`; `GET /queries/AddressUses`; `docs/architecture/SCHEMA_SUPERSET.md`; stills `20-nist-hub.png` … `25-nist-eel.png`; `pytest tests/harness/test_address_book.py tests/harness/test_party_catalog.py tests/harness/test_openapi_spec.py`.

**Hash:** `8a4add95207b44b4b7ee1328c956ef3d03e09153`

## 2026-12-19 — NIST gallery and record history

**What:** Gallery hub `docs/demo/nist/` with a page per NIST type. Official query `RecordHistory` lists who / what / when / why for any record id. Commands stamp `actor_key_id` and UTC `at` on facts.

**Why:** Clerks should see types by purpose, not one screenshot dump. Fabric world-state is a cache of unique facts; history is the join, not an overwrite. Oregon’s live list is not this interchange.

**How:** `GET /queries/RecordHistory?id=`; clerk Record history panel; Python/Go/Rust; capture/counting/audit stamp the command card on stored records; `pytest tests/harness/test_nist_catalog.py tests/harness/test_openapi_spec.py tests/harness/test_registration_http_native.py`.

**Hash:** `e6d04673ff72723093aa76802327164ac3374144`

## 2026-12-18 — Recapture create desk with NIST catalog

**What:** Recapture `/official/create` with party catalog, reporting units, and Lane races. Update gallery captions.

**Why:** The still was the old contest list. The new geography and kinds need to be visible on Pages.

**How:** Live seed plus `11-official-create.png`; `docs/demo/index.html` and `implementation.html`.

**Hash:** `7c9f6e7d13e2e841204f6c2d236f8cc1ce0ef171`

## 2026-12-18 — NIST catalog objects ZTE serves

**What:** Government catalog for reporting units, offices, administration, polling locations, headers, coalitions, party-registration counts; extra contest kinds; live EEL, voter participation, and ballot-request responses; PrecinctClose ERR BallotCounts. Conscious refusals documented.

**Why:** NIST already modeled geography, events, and canvass buckets. Skipping them left holes. XML, scanner CVR, OCR write-ins, and DRE stay out.

**How:** `services/registration/nist_catalog.py`; `docs/architecture/NIST_NO.md`; Python/Go/Rust; CreateDesk; `pytest tests/harness/test_nist_catalog.py tests/harness/test_openapi_spec.py tests/harness/test_precinct_close.py tests/harness/test_registration_http_native.py`.

**Hash:** `a61276d25f00d7eb723ff2720b19cc7cb417c98a`

## 2026-12-18 — Party catalog, lat/long, clerk card email

**What:** Government `DefineParty` catalog; Register stores NIST lat/long, `geocode_status`, and building `colocator`; enroll maps a hardware card to seat, role, and email.

**Why:** Closed primaries and option party need a list for this election. Geocode should not rerun. Clerks are not a password table.

**How:** Python/Go/Rust registration; `/official/create`, `/official/register`, `/official/clerks`; `pytest tests/harness/test_party_catalog.py tests/harness/test_openapi_spec.py tests/harness/test_registration_http_native.py`.

**Hash:** `853af5efb8259c69377c00ab5b8f8574ddf4e34c`

## 2026-12-18 — Absentee reconciliation, in-person overrides mail

**What:** Mail and door join on `person_id`. In-person `U` supersedes a counted mail `U`. Same printed `U` twice stays stuffing. Night mail totals get a public `AbsenteeReconciliation` delta.

**Why:** Officials count absentees on election night. First-check-in-wins was the door talking to itself, not mail vs showing up.

**How:** `RecordMailReceived` / `RecordMailCounted` / `ReconcileAbsentee`; query `AbsenteeReconciliation`; Python/Go/Rust capture; `pytest tests/harness/test_absentee_reconciliation.py tests/harness/test_precinct_close.py tests/harness/test_capture_http_native.py tests/harness/test_openapi_spec.py`.

**Hash:** `dee38265d52b4f28f5bc2375ee48ce8206abef70`

## 2026-12-18 — Command matrix, precinct scope, CompensateCommand

**What:** CHOICES locks a published command matrix: mostly one live key; 3-of-5 is versioned policy. Keys carry `precinct_scope` (`*` or a list). Out of scope is 403. `CompensateCommand` is append-only rollback.

**Why:** Docs still said 3-of-5 while the cases were becoming one clerk key. Isolation has to live in the service, and rollback has to exist before Bill has `*`.

**How:** `hardware_keys.precinct_scope`; `CompensateCommand` / `GET /queries/Compensation`; Go/Rust refuse the same matrix; `pytest tests/harness/test_registration_http.py tests/harness/test_registration_http_native.py tests/harness/test_openapi_spec.py`.

**Hash:** `88e5bec3abf124c673b019ff25bce02784c730b7`

## 2026-12-18 — Virtual election plumbing is the default

**What:** `python3 scripts/virtual_election.py` registers, checks in, dual-commits, and counts. `--occupancy-only` is the skip-door path. CLI appends facts to the native Fabric peer; pytest stays DuckDB.

**Why:** Occupancy-only was not a test of the door. The lab peer is one node; leftover cutoff must not become this election's working set.

**How:** default `run_plumbing`; `--no-fabric`; `VirtualElectionFabric.list_facts` returns empty so DuckDB starts clean.

**Hash:** `fb967cb16d9417951952b1d50bdb1fac230f1ed0`

## 2026-12-18 — Virtual election register and check-in

**What:** `--plumbing` registers the comic roll, skips ineligible names, checks in eligible people, issues U, dual-commits platen scans, then C++/Go/Rust occupancy reports agree.

**Why:** Occupancy-only never opened the door. A clerk demo should fail RegisterVoter, Eligibility, and PrecinctClose in software too.

**How:** `virtual_plumbing.py`; `python3 scripts/virtual_election.py --plumbing --limit 8`; `pytest tests/harness/test_virtual_plumbing.py`.

**Hash:** `07a0b331deb1b2147158078030b4302cabee062d`

## 2026-12-18 — Virtual election platen skew and flip

**What:** Each virtual-election face is skewed −10..+10° and maybe fed upside down, then straightened before occupancy.

**Why:** Skip-scan still has to prove the fiducial path, not only oval paint.

**How:** `scan_issues.abuse_scan`; larger corner crops on `orient.py`; `pytest tests/harness/test_scan_issues.py`.

**Hash:** `2455e58fe534f73445dd3d47765f3db2a3a6073a`

## 2026-12-18 — Marked ballots on the demo gallery

**What:** Gallery shows filled Dunes, Oakridge, Westfir, and Eugene faces for four comic-book names.

**Why:** The virtual election was only a tally until someone could see a marked sheet.

**How:** `--demo-shots`; `marked-*-web.png` in `docs/demo/shots/`; index and implementation figures.

**Hash:** `fb97d4c3e763dd1bd06cee71605c4e623b005f86`

## 2026-12-18 — Virtual Lane election

**What:** Lab election without a scan: comic roll on the four E-019 precincts, occupancy paint, one stray then cleaned faces, virtual shuffle, Go and Rust counters, ERR tally.

**Why:** Confirm the pieces already in the tree actually close a count.

**How:** `virtual_election.py`; `scripts/virtual_election.py`; `test_virtual_election.py`; [virtual-election.md](virtual-election.md).

**Hash:** `8b2554a7aaea98a064e2e92fdc5c3c897b8a8dea`

## 2026-12-18 — Link Pages to grok.me rules

**What:** Demo Pages and README call [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me) the rules and philosophy site.

**Why:** Keeping the same offer copy on two hosts was tedious.

**How:** Gallery, implementation, and API nav; README item 10; [docs/demo/README.md](demo/README.md).

**Hash:** `7aad6ecee8fce3f609045e451965f4ab3c1edca7`

## 2026-12-18 — Test rows for Lane samples and oracles

**What:** Language tables list Sample ballots from Lane County, Sample voters from comics, Felon oracle, and Geolocate oracle (PO-box residence) as Python lab.

**Why:** Those fixtures were already in the repo; the “What is built” Test section still stopped at pytest.

**How:** [README](../README.md) Test table; [implementation.html](demo/implementation.html) Test table.

**Hash:** `70cfd346d72bfa15cf868b235b5aeffc047dc15d`

## 2026-12-18 — Plain-language Pages copy

**What:** Gallery and implementation captions drop recapture commands, lab flags, and protocol jargon.

**Why:** A clerk or funder should not have to know Vite, VRI, or `?lab=1` to read the demo.

**How:** `docs/demo/index.html`, `implementation.html`, `swagger.html`.

**Hash:** `1ea15283e72f7afde49cc7da4eff4433d99d85d7`

## 2026-12-18 — Scale iOS stills to phone width

**What:** Gallery and implementation HTML show Simulator captures at 17.5rem, not full column width.

**Why:** Retina iPhone rasters looked like desktop screenshots when `img { width: 100% }`.

**How:** `.phone` / `.phones` on `docs/demo/index.html` and `implementation.html`. Same PNG files.

**Hash:** `36a6696e317edce76da4a40353cb23500d7c84d1`

## 2026-12-18 — Complete Swagger on the demo site

**What:** GitHub Pages ships the full Swagger UI for `zte-cqrs.yaml` (every command, query, preview PNG/PDF, YAML export, schemas), plus Redoc and the YAML file.

**Why:** The gallery only had a cropped `/docs` still. The contract was not readable on twinforces.github.io/zte.

**How:** `docs/demo/swagger.html`; Pages copies `docs/contracts/openapi/zte-cqrs.yaml` to `/openapi/` and Redoc to `/api/`.

**Hash:** `290089ce39db0038a2f1c023520c4ea0182235c0`

## 2026-12-18 — Recapture clerk desks against the Lane comic sample

**What:** Gallery stills of `/official` hub, register, create, and design plus the public board, seeded with the Lane County E-019 catalog and comic-book roll.

**Why:** Hopper/Mayor kitchen-sink stills were not the sample election.

**How:** `seed_lane_election.py --live`; Vite 5173 without `?lab=1`; `docs/demo/shots/10-official-hub.png`, `03-official-passkey.png`, `06-official-roll.png`, `11-official-create.png`, `09-official-ballot-viewport.png`, `01-public-board.png`.

**Hash:** `4b080efe537217e065218293b496c89ebb7750e9`

## 2026-12-18 — Per-page stills, contest hairline, nationwide comic roll

**What:** One PNG per letter face. Hairline between contests. One nationwide IRS 990 address per two-word comic catalog name (1169).

**Why:** Stacked rasters hid page two. Contests ran together. Lane-only streets were not a fake election.

**How:** `GET /preview/ballot.png?page=`; `_pack_pages` hairline; `comic_irs990_addresses.json`; `scripts/seed_lane_election.py`.

**Hash:** `54f775af7ff6d318471fa1d40ecb382f9a22b075`

## 2026-12-18 — Lane County ballot pages, comic roll, two demo oracles

**What:** Letter stills for Dunes City, Oakridge, Westfir, and Eugene styles. Fake roll is First Hero|Villain Last from the comic catalog plus Lane County IRS 990 addresses. Villain middles are felons; PO: colocators are not residences.

**Why:** One clerk catalog is not an election. The first oracles need obvious fakes and a real PO-box signal.

**How:** `scripts/seed_lane_election.py`; `comic_voters.py`; `demo_oracles.py`; `tests/harness/testdata/lane_irs990_addresses.json`; `docs/demo/shots/lane-*.png`.

**Hash:** `dceeead57eb5f3791127c6dce6ac3d5e5701961b`

## 2026-12-17 — Lane County Nov 3 2026 proof ballots in the designer

**What:** Vendored Lane County Clerk E-019 proof ballot content (72 contests, 112 filed candidates). Parser plus pytest rebuild Dunes City (vote-for-3), Oakridge, and Westfir write-in styles through DefineContest / DefineOption / AssignStyleContest.

**Why:** Designer tests were a fake Mayor race. A real county catalog shows n-of-m city councils, local measures that are not on every precinct, and offices with no candidate filed.

**How:** `third_party/lane-county-or/`; `lane_county_proof.py`; `tests/harness/test_lane_county_proof.py`; `test_lane_county_designer.py`.

**Hash:** `12957c2c7afe5c573f58f9c08901aac6c4cce02e`

## 2026-12-17 — Recapture NIST clerk stills

**What:** Gallery stills of the VRI register desk, ERR create desk, BallotFormat design desk, hub, public board, and ACK. Seed Hopper carries a numbered-thoroughfare address.

**Why:** Twinforces Pages still showed the three-field roll.

**How:** [docs/demo/](demo/); Vite 5173 without `?lab=1`.

**Hash:** `f2881f23d0dd295baae8f5933491cb1bf362dac6`

## 2026-12-17 — Clerk desks cover NIST VRI, ERR, Ballot Format

**What:** `/official/register` posts a VRI person, address, ids, classifications, and request. `/official/create` takes ERR contest fields. `/official/ballotdesign` takes BallotFormat. Official lookup returns the stored VRI document.

**Why:** Three name fields were not the interchange schema.

**How:** `clients/web/src/vriForm.js`; `RegisterDesk.jsx`; `CreateDesk.jsx`; `BallotDesignDesk.jsx`; `vri_json` / `err_json` on DuckDB; Go/Rust OfficialVoterRecord merge.

**Hash:** `a63fc4174f016f74b0118b4a1b3bd2142c859ad8`

## 2026-12-17 — Seven AWS instances together; seven Linux PCs back

**What:** Leftover menu sums the seven AWS roles (~$125–170/week, ~$540–745/month). Seven 16–32 GB Linux PCs plus KVM (~$2,950–$5,300) match those jobs.

**Why:** Cloud bill is one check. Metal needs seven boxes, not five, once observer, seed, load-test, and four peers exist.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `dc248f88146c9ed6e061391c3225bca256f58916`

## 2026-12-17 — Recapture clerk desk stills

**What:** Gallery stills for `/official` hub, register, create, and ballotdesign. No `?lab=1`.

**Why:** Kitchen-sink screenshots no longer match the desks.

**How:** [docs/demo/shots](demo/shots/); [index.html](demo/index.html).

**Hash:** `aec0691cc130973bab6208445ba77ed9d89307b0`

## 2026-12-17 — Rough clerk desks under /official

**What:** `/official` is a hub. `/official/register`, `/official/create`, `/official/ballotdesign` split the kitchen-sink console. Correction proposes removal plus a new registration.

**Why:** One page of three boxes is not a registration desk. There is still no `UpdateVoter`.

**How:** `clients/web/src/Official.jsx`; `RegisterDesk.jsx`; `CreateDesk.jsx`; `BallotDesignDesk.jsx`; `officialPath.js`.

**Hash:** `c14595c1cad80d1c5723bb5141581ca107e04fe8`

## 2026-12-17 — Load-test VM as a spot

**What:** Leftover list adds one 16–32 GB AWS spot to drive load (~$12–25/week). Not Fabric, not the observer.

**Why:** Load generation should not share a peer or the OpenSearch box. Spot death is fine.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `2f96eb4a87433ce2217afbeaabf655172ff7bf1a`

## 2026-12-17 — One Fabric VM stays up

**What:** Leftover Fabric is one on-demand VM plus four spots. Observer box stays a different always-up machine.

**Why:** If every ledger VM can vanish, there is no network to rejoin.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `441c741e5c5ad736d555d9fe6460992e3fe7174b`

## 2026-12-17 — Observer box separate from Fabric spots

**What:** Leftover AWS is two rows: one on-demand observer (OpenSearch, Grafana, Redis; Graylog optional) and five Fabric spots. Sinks do not share peer VMs.

**Why:** Killing a ledger node must not take down public search or charts. OpenSearch is not Fabric.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `66a1257b42f68199b5ea5661ea8704166574a0d7`

## 2026-12-17 — Collator session + ADF; AWS spots; drop CL6 and hosted board

**What:** Leftover check list drops public-board rent, CL6, automatic tower, and five mini-PCs. Collator time is a one-shot IRL riffle test. ES-590W scans that pack. Five AWS 16 GB spots (~$60–80/week). Board stays screenshots or grok.me.

**Why:** Hosted board is not better than stills. Desk CL6 is not the mixer. Spot death is the ledger test.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `0729412d039df5eaf898d5a53255c794f6fb2cfd`

## 2026-12-17 — KVM inside the five-PC row; public board not apps

**What:** 8-port KVM is in the five 64 GB Linux PCs price (~$7,650–$7,900). Leftover “hosted bulletin” is renamed public board hosting. Phone apps are not that row.

**Why:** A separate KVM line looked like an extra ask. “Bulletin” read as mobile.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `4a7f2117dfa6508f3d64194691370da6b04fa1f2`

## 2026-12-17 — Leftover menu: cheapest first, print-shop time, KVM

**What:** `#not-yet` is cheapest-to-dearest. Print-shop collator rental first. Five 64 GB Linux boxes plus an 8-port KVM. Studio last. Fraud/DOT RAM is one sentence in the overview. No kit totals.

**Why:** Inside baseball and kit sums hid the ask. Five Linux boxes are a cluster, not a faster laptop.

**How:** [implementation.html](demo/implementation.html).

**Hash:** `b0a0fc386fb86498f715b1571f415132cd375a8b`

## 2026-12-17 — CL6 is a lever gatherer; automatics are high four figures

**What:** Martin Yale CL6: load six bins, pull the lever, top sheet from each. Hands still riffle. Automatic friction collators are high four figures (FC-10 / DFC-100 class).

**Why:** The cheap machine is not a mixer. Do not price a riffle as if the lever did it.

**How:** [26-shufflers.md](architecture/26-shufflers.md); [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `a050450e015b3c479d14ecd8c3772eff922f091b`

## 2026-12-17 — Five riffle cycles: 6-bin ≈ prime-from-100

**What:** Capture shuffle is a riffle into 6–12 bins. IRL, about five cycles on six bins mixes like five cycles of the withdrawn prime-step from ~100 piles. CL6 trays are the lab SKU. Do not log \(k=5\).

**Why:** There is no 100-bin collator. Five is observed saturation, not a published pass count.

**How:** [26-shufflers.md](architecture/26-shufflers.md); [CHOICES.md](architecture/CHOICES.md); [implementation.html](demo/implementation.html).

**Hash:** `0c1f818d99d63c0488dc14f3de952b2744ed162b`

## 2026-12-17 — Not-yet: ES-590W and CL6 as the cheap paper path

**What:** Lab ADF is the Epson WorkForce ES-590W at $449.99 (100-sheet duplex). Lab mixer is the Martin Yale CL6 6-bin ($120–220). FC-10 and fi-8170 stay as step-ups. Studio kit drops to ≈ $26k–27k.

**Why:** Those SKUs exist at office-supply prices. The $6k collator was the print-shop machine, not the first lab buy.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `1a3b1aeb99a2a981abeef482e7b8a90ff5a23105`

## 2026-12-17 — Not-yet: max-RAM Studio and five mini-PCs

**What:** Price the compute row at M5 Ultra 512 GB unified ($22,299–29,799, soldered). Add a five mini-PC cluster alternative ($2k–7.5k). Lab kit with Studio ≈ $32k–36k.

**Why:** RAM cannot be added later. The box is also for fraud/DOT local models, not only election Compose. Mini-PCs are the independent-kernel Jepsen option.

**How:** [implementation.html](demo/implementation.html) `#not-yet`.

**Hash:** `8cafe898196055e7297a5ca1bdcd6bdd71bc2761`

## 2026-12-17 — Not-yet: clerk routes are time, Jepsen box is hardware

**What:** `#not-yet` splits time (`/official/register`, `/official/create`, `/official/ballotdesign`, voter edit, live Fabric Jepsen) from a check (Studio, collator, ADF, YubiKeys, YubiHSM). Dropped cloud-Fabric-as-the-gap.

**Why:** Those desks do not need money. Docker on a fat Mac is for partitioning a real node set, not for pretending endorsement.

**How:** [implementation.html](demo/implementation.html); [grok-me-implementation.md](demo/grok-me-implementation.md).

**Hash:** `2ce738ab571817a79e38a5089acc43d18414c4e6`

## 2026-12-17 — Implementation page: priced lab menu

**What:** Replaced the stale “not yet” cost buckets with a funder menu: public ACK URL, five-org Fabric for a month, collator, bulk-fed scanner, FIPS keys. App Store/Play are not a line item.

**Why:** Store accounts exist. Phones need an HTTPS endpoint. Hardware and cloud have street prices a check can pick.

**How:** [implementation.html](demo/implementation.html) `#not-yet`; [grok-me-implementation.md](demo/grok-me-implementation.md).

**Hash:** `919334a8ec64c8fe19aa66bec2d1018c90998aa1`

## 2026-12-17 — Implementation gallery: language tables and latest stills

**What:** `docs/demo/implementation.html` Did section is the README language checkmark tables. Timeline uses the recaptured web stills plus iOS board, ACK, and canary.

**Why:** GitHub Pages should show what is built by language, and the Patriot canary glass, not an old bullet list.

**How:** [implementation.html](demo/implementation.html); [README](../README.md) “What is built (by language)”; `docs/demo/shots/ios-*.png`.

**Hash:** `029bf744e345ae2ef8ec0745b25661a470e55f21`

## 2026-12-17 — iOS canary view shows the recorded sheet

**What:** Canary glass puts the occupancy-filled ballot image under the Patriot greeting, then the mark/empty list. Fixture asset is the demo sheet with Ada Lovelace and parks Yes filled.

**Why:** “Here is your ballot” is a picture, not only a table.

**How:** `CanaryBallot.imageset`; `CanaryView`; `image_asset` on `screen_from_canary_page`.

**Hash:** `ec0dd555c0284d40f715fbecece5a9105130c2f9`

## 2026-12-17 — iOS canary view: Patriot greeting and occupancy record

**What:** Simulator canary tab greets a Patriot and lists how the sheet was recorded (mark / empty per option). Ordinary ACK stays contest-free. `./scripts/ios_screenshots.sh` writes `ios-canary.png`.

**Why:** Canaries volunteered to vote in public. They get the occupancy record after reveal. Everyone else gets an ACK.

**How:** `CanaryView` / `CanaryViewModel`; `screen_from_canary_page`; [11-clients-mvvm.md](architecture/11-clients-mvvm.md); [23-canary-oracle.md](architecture/23-canary-oracle.md).

**Hash:** `d07b9ac0f60a687e42ae974a66a3c2815e2425e2`

## 2026-12-17 — Projected-user glass hides lab lectures

**What:** Public board, ACK, official console, and iOS Simulator stills drop architecture lectures, PLACEHOLDER walls, JSON dumps, and “no contest list” asides. Implementers append `?lab=1`. Demo gallery recaptured.

**Why:** Projected users do not need the lab manifesto on the product glass.

**How:** `labChrome.js`; Views in `clients/web` and `clients/ios`; [11-clients-mvvm.md](architecture/11-clients-mvvm.md); `docs/demo/shots/`.

**Hash:** `0bc5a3359efc0df3b32068dc4f98fe901e05d90c`

## 2026-12-17 — iOS Simulator screenshots (no App Store)

**What:** SwiftUI public board + ACK on the iPhone Simulator. `./scripts/ios_screenshots.sh` writes gallery stills. Signing off.

**Why:** Native View without TestFlight. Same ViewModel copy as Python/JS. Frozen fixtures, not a store binary.

**How:** `clients/ios/`; [11-clients-mvvm.md](architecture/11-clients-mvvm.md); `docs/demo/shots/ios-*.png`.

**Hash:** `630d4ecc2d2fbb97bd213936d6529f46f7197b89`

## 2026-12-17 — Repository layout on the README

**What:** Root README tables for `clients/`, `docs/`, `infra/`, `scripts/`, `services/`, `tests/`, `third_party/`.

**Why:** A clone should name every folder without opening each nested README.

**How:** [README.md](../README.md) “Repository layout”.

**Hash:** `c65f495b8a02c6deb570431fef0cb5e3a1f60f0b`

## 2026-12-17 — Kubernetes is slow, not heresy

**What:** Record that Docker-on-laptop RAM, not a crypto ban, is why the lab is native. Kubernetes is not v1 and not a precinct control plane.

**Why:** “No Kubernetes” next to XML and DRE overstated the objection.

**How:** [CHOICES.md](architecture/CHOICES.md); [14](architecture/14-open-questions.md); [compose README](../infra/compose/README.md).

**Hash:** `67bdfa1a4f0229e8fa5e9c454187022ffffd0538` 

## 2026-12-17 — Native GitHub Actions harness

**What:** CI installs Go 1.23, Rust 1.84, and g++ and runs pytest so occupancy, CQRS HTTP, and `zte-ssl-platform` build. Toolchain skips fail the job. README language tables.

**Why:** A Python-only green check was a skip-shaped lie. Push must prove the polyglot stack and host TLS reject-invalid on Linux.

**How:** `.github/workflows/contracts.yml` `harness` job; `ZTE_CI_REQUIRE_NATIVE`; C++ tests accept `g++`; [README](../README.md) tables.

**Hash:** `814dede8c72b969fd8c9809c38e71c7430ac2532`

## 2026-12-17 — Linux doctor, g++, Fabric tarballs

**What:** Doctor accepts `g++` as well as `clang++` and requires Go 1.23. C++ `build.sh` uses `scripts/cxx.sh`. Fabric fetch pins linux-amd64 and linux-arm64 tarballs (sha256sum or shasum).

**Why:** Linux is already CI and a likely office OS. A Mac-only doctor is a fake bootstrap. Windows is not this lab.

**How:** [ops/bootstrap.md](ops/bootstrap.md); `scripts/doctor.sh`; `infra/fabric/native/fetch.sh`.

**Hash:** `519962ebea45ecd35502695f326858475c129499`

## 2026-12-17 — New-machine doctor and bootstrap

**What:** `scripts/doctor.sh` names missing toolchains. `scripts/bootstrap.sh` venv, native builds, TLS check, pytest. Fabric is `--with-fabric`.

**Why:** A clone is not a lab. Do not hide a missing clang++ or rustls behind Compose.

**How:** [ops/bootstrap.md](ops/bootstrap.md).

**Hash:** `e77fffc719984e1a833fa7b43f8a8b8e1a7930f0`

## 2026-12-17 — rustls platform TLS check

**What:** `zte-ssl-platform` runs a rustls/ring sibling: tamper handshake plus the same Wycheproof files. Python remains OpenSSL.

**Why:** Go `crypto/tls` and rustls are not OS SSL. A `goto fail` in one must not hide in the other.

**How:** `services/ssl-platform/rust/`; Go orchestrator; [ops/ssl-platform.md](ops/ssl-platform.md); `pytest tests/harness/test_ssl_platform.py`.

**Hash:** `071e530f988a063f8c628fcd0332d8f8a1a69539`

## 2026-12-17 — Wycheproof on the host TLS libraries

**What:** `zte-ssl-platform` runs C2SP Wycheproof ECDSA P-256 and RSA-2048 SHA-256 vectors through this box’s Go `crypto` and `openssl dgst -verify`.

**Why:** Our tamper test is one byte. Other people’s invalid-must-fail suite is the rest of the class.

**How:** vendored `testdata/wycheproof/` (Apache-2.0); [ops/ssl-platform.md](ops/ssl-platform.md); `pytest tests/harness/test_ssl_platform.py`.

**Hash:** `45d74132e352d88ddc8e9a3c9006415afd8f76c5`

## 2026-12-17 — Platform TLS reject-invalid

**What:** Operator note to run a host check that invalid TLS signatures fail. Go `zte-ssl-platform` plus optional `openssl verify`.

**Why:** A completed handshake is not a test. `goto fail` returned success without verifying. FIPS CAVP is the wrong layer.

**How:** `services/ssl-platform/go/`; [ops/ssl-platform.md](ops/ssl-platform.md); [31-ssl-platform.md](architecture/31-ssl-platform.md); `pytest tests/harness/test_ssl_platform.py`.

**Hash:** `1a979bc625c37806b17de9e588eb92748596da05`

## 2026-12-17 — Revoked-key cache with TTL

**What:** Command auth checks an in-process set of revoked PIV ids. Miss is No. TTL rebuilds from the ledger. Revoke also remember()s immediately.

**Why:** We ask “is this card dead?” on every command. Almost always No. Do not wait a Fabric round-trip for that.

**How:** `revoked_cache.py`; Go `revoked.go`; Rust `Revoked`; `ZTE_REVOKE_CACHE_TTL_SECONDS` start 5; `pytest tests/harness/test_revoked_cache.py`.

**Hash:** `e75725105e986236b2574c8aa50957dec73e4627`

## 2026-12-17 — RevokeHardwareKey

**What:** `RevokeHardwareKey` immediately marks an enrolled PIV `valid=false`. Official query `HardwareKey`. Last remaining seat key still revokes (`last_key_for_seat`).

**Why:** PKI without revoke is a password you cannot change. Stolen card in seconds. No hard-delete of keys.

**How:** Python / Go / Rust registration; [25-auth-piv.md](architecture/25-auth-piv.md); `pytest tests/harness/test_registration_http.py tests/harness/test_registration_http_native.py tests/harness/test_openapi_spec.py`.

**Hash:** `31ead68d9ad4547290cb726cd827f8804132dc3d`

## 2026-12-17 — Command×PIV meters and store-drift auditor

**What:** Command timers nest `by_actor` for enrolled PIV. Go `zte-ledger-audit` diffs command journal vs store. Operator doc: chart, then tattle.

**Why:** Services cannot enforce a CouchDB poke. Alarms need a Grafana level. PKI without revoke is a password you cannot change.

**How:** Go/Rust Timer `by_actor`; `services/ledger-audit/go/`; [30-ledger-audit.md](architecture/30-ledger-audit.md); [ops/ledger-audit.md](ops/ledger-audit.md); `pytest tests/harness/test_timer_polyglot.py tests/harness/test_ledger_audit.py`.

**Hash:** `c76e6a383917a5258b85d5fabfd6921bbb3f9604`

## 2026-12-17 — Boring Image Rectangles (was LCD)

**What:** The shared C++ hash + rectangle copy is named Boring Image Rectangles. `zte-boring-rects` replaces `zte-lcd`.

**Why:** LCD was a bad name. This library is boring on purpose: file SHA-256 and packed-gray boxes, not a display and not a classifier.

**How:** `services/counters/boring-image-rectangles/`; `pytest tests/harness/test_boring_image_rectangles.py`.

**Hash:** `de6790b3f6a7902a2865cc6cc09d9d9ed6316933`

## 2026-12-17 — FastAPI is original prototype; Fabric is a LedgerDriver plug

**What:** FastAPI `app.py` files are labeled original prototype / pytest host. Fabric stays behind `LedgerDriver` as a test/harness client of a pluggable ink port.

**Why:** “Leftover” sounded like forgotten production. Handlers must not import Fabric; another crypto ledger can implement the same JSON.

**How:** `app.py` module docs; [05-drivers.md](architecture/05-drivers.md) / [LedgerDriver.md](contracts/drivers/LedgerDriver.md); [17-languages.md](architecture/17-languages.md).

**Hash:** `db8aa566f9a67ed179310b58334a246f4d70a629`

## 2026-12-17 — Go load cannon for election-day hot paths

**What:** `zte-load` hits counting occupancy triples, capture door/scan, and registration public reads. JSON summary is requests, errors, error_rate, p95, rps. Ids stay off the series.

**Why:** Live heat is scan/commit, three counter reports per set, and roll lookups/reads. Audit is small. Python must not generate the RPS.

**How:** `services/load/go/`; `pytest tests/harness/test_load_go.py`.

**Hash:** `503c669c21319c14fb88e6e47af1c1c88ba574c2`

## 2026-12-17 — Mark success or error; alert on error_rate

**What:** Each CQRS HTTP call marks the entry Timer, then a success or error Meter. Snapshot `error_rate` is errors/entries. Grafana charts the ratio.

**Why:** Absolute error counts lie under load. Ten errors in ten requests is a different office than ten errors in ten thousand.

**How:** `dw_timer.error_rate`; `observe_http` `{name}.success`; native Registry success/error meters; `zte_timer_error_rate`; `pytest tests/harness/test_dw_timer.py tests/harness/test_timer_polyglot.py tests/harness/test_observability.py tests/harness/test_grafana_timers.py`.

**Hash:** `1f3dbbc49fbc22f919602f03f7b563c5c64aaa51`

## 2026-12-17 — Timer is Histogram plus Meter

**What:** Timer is composition of Histogram (durations, p95/p99) and Meter (`mark`, 1/5/15 EWMA). Python, Go, and Rust match.

**Why:** Dropwizard rates are a mark next to a histogram, not a fused Timer formula.

**How:** `dw_timer.Histogram`; `timer/{go,rust}` `Histogram`; `pytest tests/harness/test_dw_timer.py`.

**Hash:** `b6c45b01984f99114cea1e39a98c689f7f7b891d`

## 2026-12-17 — Go and Rust Timer on CQRS HTTP

**What:** Native Go and Rust CQRS HTTP share Python’s Timer: interpolated p95, 1/5/15 EWMA, `GET /metrics` as `ZTE.TimerSnapshot`. Ids stay off meter names.

**Why:** Go and Rust must keep the same feature set. The Timer is an operational necessity, not a Python-only harness toy.

**How:** `services/observability/timer/{go,rust}/`; Wrap/Guard on counting, registration, capture, audit HTTP; `pytest tests/harness/test_timer_polyglot.py`.

**Hash:** `6e22c5c9ca60608d9d6c474807c4f73da89db98c`

## 2026-12-17 — Timer p95 interpolates; rates stay

**What:** Timer p95/p99 use linear interpolation `q*(n-1)`. Dropwizard 1/5/15 EWMA rates are unchanged. Codahale UniformSnapshot `q*(n+1)` no longer pins p95 at max until 20 samples.

**Why:** That 20-sample ceiling was a Codahale war story, not a feature. Rates are the load average we still want.

**How:** `dw_timer.interpolated_quantile`; `pytest tests/harness/test_dw_timer.py`.

**Hash:** `429e79b826543c11c98940f9b94e414ec9c15ee8`

## 2026-12-17 — Counting HTTP in Rust

**What:** Occupancy agreement, occupancy wires, virtual shuffle, mulligan, and write-in CQRS HTTP run in Rust as well as Go.

**Why:** Election-day counting HTTP cannot live in only one compiled language.

**How:** `services/counting/http-rust/`; `pytest tests/harness/test_counting_http_go.py`.

**Hash:** `dbc926f9fe996459acff74389ce38e1728deaba1`

## 2026-12-17 — Leftover CQRS HTTP in Go and Rust

**What:** Audit RLA/observer, counting write-ins, capture commit/publish, and registration canary/election-definition CQRS HTTP run in Go (and Rust where that service already had a native binary). Python is tests only.

**Why:** Election-day millions of operations are not a Python network service. The leftover FastAPI commands were still the production path.

**How:** `services/audit/http-{go,rust}/`; counting `writein.go`; capture `CommitImagePair`/`PublishImages`; registration `canary.go` plus Rust leftovers. `pytest tests/harness/test_audit_http_native.py tests/harness/test_counting_http_go.py tests/harness/test_capture_http_native.py tests/harness/test_registration_http_native.py`.

**Hash:** `10ac61454e6de15a19474e0d99d5a63c26710820`

## 2026-12-17 — Voter-list and scanning HTTP in Go and Rust

**What:** Registration 3-of-5 roll CQRS and capture PNG hopper / door-log CQRS run in Go and Rust. Python FastAPI stays the harness.

**Why:** Network services under load are not Python. Counting already left; voter list and scanning had to follow.

**How:** `services/registration/http-go/` `http-rust/`; `services/capture/http-go/` `http-rust/`; `pytest tests/harness/test_registration_http_native.py tests/harness/test_capture_http_native.py`.

**Hash:** `6844f6ffae7675b4066c1bc155fd8be7f01cfdb6`

## 2026-12-16 — Counting HTTP in Go

**What:** Occupancy agreement, occupancy wires, virtual shuffle, and mulligan CQRS HTTP run in Go. Python FastAPI stays the harness.

**Why:** Python is not the right language for a network service that has to sit under load.

**How:** `services/counting/http-go/`; `pytest tests/harness/test_counting_http_go.py`.

**Hash:** `4796c0a6f8a6d9efbee4255c38c8be8712db7429`

## 2026-12-16 — Occupancy agreement and shuffle in C++ Go Rust

**What:** Independent C++ / Go / Rust CLIs match Python occupancy agreement (no average) and virtual shuffle order plus hash.

**Why:** One Python adjudicator is a single stack that could certify. Counters were already three languages; agreement and shuffle were not.

**How:** `services/counting/agree/`; `services/counting/shuffle/`; `pytest tests/harness/test_agree_polyglot.py tests/harness/test_shuffle_polyglot.py`.

**Hash:** `939da744fd9b98691ecf07e46ab54324417eeec8`

## 2026-12-16 — We-did is a subsystem outline

**What:** Public “we did this” is the running system by major piece. “Why you care” stays a separate section for the IC, money, and freeze arguments.

**Why:** The last two days were easy to lose in protocol weeds. Readers need the outline first.

**How:** `docs/demo/implementation.html` `#did` / `#why`; `docs/demo/grok-me-implementation.md`.

**Hash:** `866d098e2c4ae65a733fc70712a786b4195e7bda`

## 2026-12-16 — Why this was necessary

**What:** Public section retitled. Five-role rule out. Intelligence Community link, money-grade books (Pacioli 1494), scan/count split, yard-sign audit, freeze as existing plus a transparent USG list.

**Why:** The page is why the software had to exist, not a seat inventory.

**How:** `docs/demo/implementation.html` `#did`; `docs/demo/grok-me-implementation.md`.

**Hash:** `dfa6bd9c798bdbe66d2f1349cfea02105532c4d5`

## 2026-12-16 — Zero trust is cybersecurity’s

**What:** Public copy names cybersecurity as the source of “do not trust the operator.” It is not an unexplained civic slogan.

**Why:** “The standard” with no owner fails a stranger.

**How:** `docs/demo/implementation.html`; `docs/demo/grok-me-implementation.md`.

**Hash:** `3d106deff47feaa6267f3de769b4763c037559ca`

## 2026-12-16 — We-did in plain words

**What:** Public we-did spells out pile of paper, photographs, marks, volunteer checkers, and a signed voter list. No project shorthand.

**Why:** A stranger cannot guess what “stack” means.

**How:** `docs/demo/implementation.html` `#did`; `docs/demo/grok-me-implementation.md`.

**Hash:** `8604a738786c13ee8bac47835e6fc03e32b441d1`

## 2026-12-16 — We-did Hemingway cut

**What:** Restored the long we-did, then dropped sentences a public reader does not need. Kept the claims. Cut origin stories, leftovers, and asides.

**Why:** Three bullets over-cut. A transcript under-cut. Each remaining sentence has to earn its keep.

**How:** `docs/demo/implementation.html` `#did`; `docs/demo/grok-me-implementation.md`.

**Hash:** `eef9c263695170c77af0e97f2a20c34c78b4ed9b`

## 2026-12-16 — We-did is one argument

**What:** Public we-did is ledger, paper split from count, and an open day. Interview asides are out.

**Why:** A list of private reasons is not the main point.

**How:** `docs/demo/implementation.html` `#did`; `docs/demo/grok-me-implementation.md`.

**Hash:** `e7423dbc267bb30fa1cc232102b5f2344c990555`

## 2026-12-16 — We-did is why we built it

**What:** Public we-did restated from the interview reasons: future-facing, zero trust, ledger-as-money, detection into prosecution, canaries because total secrecy was over-specified. Not a verbatim quote sheet.

**Why:** The review had the stack. It did not have why those picks exist.

**How:** `docs/demo/implementation.html` `#did`; `docs/demo/grok-me-implementation.md`.

**Hash:** `3937d6aca671416c865e9215ce12bfbc59343fc4`

## 2026-12-16 — We-did is why it is cool

**What:** Public “we did this” is a review: why the system is cool across roll, sunlight, paper cameras, triple count, canaries, freeze, and detection. Not three examples. Not a stack inventory.

**Why:** Ledger, AirPrint, and canary were the altitude. The review has to cover the whole day.

**How:** `docs/demo/implementation.html` `#did`.

**Hash:** `ee1c7a4a08d7e2b7475dd57547a0feadba91e68c`

## 2026-12-16 — We-did list is three claims

**What:** Public implementation page “we did this” is ledger, AirPrint/AirScan (orientation and stray marks), and canaries. Cost is one line. The weeds stay in the election-order map.

**Why:** A victory lap is who/what/when, paper in and out of a kitchen MFP, and a scarce public check. It is not a stack inventory.

**How:** `docs/demo/implementation.html`.

**Hash:** `4e4a6b188d01e874454854231b186fc104f02839`

## 2026-12-16 — Implementation gallery in election order

**What:** Public stills site gains `implementation.html`: every shipped feature in register → candidates → ballots → personnel → hardware → freeze → run → process order, plus we-did / not-yet lists by cost. Existing screenshots reused. Paste copy for grok.me.

**Why:** Four weeks of software needs a victory lap a lay person can walk, without claiming native apps or paid push that do not exist.

**How:** `docs/demo/implementation.html`; GitHub Pages.

**Hash:** `b507ae7f8816e814f586339b66a2d51bf838b73f`

## 2026-12-16 — gRPC CQRS binding omits id meters

**What:** Optional gRPC `Command` / `Query` RPCs forward to FastAPI. Election documents stay compact JSON in `json_body`. RPC names are not ops and not ids. Meters stay `command.{Op}` / `query.{Op}`.

**Why:** Polyglot counters need stubs. Proto must not become a private dialect. A series per voter hides the office-wide rate.

**How:** `docs/contracts/grpc/zte-cqrs.proto`; `pytest tests/harness/test_cqrs_grpc.py`.

**Hash:** `ad2550f518d73a824b22f010baf2780991453840`

## 2026-12-16 — IPP Scan imaging omits device-id meters

**What:** `IppScanImagingDriver` pulls PNG over IPP (`Get-Printer-Attributes`, `Create-Job`, `Get-Next-Document-Data`, `Cancel-Job`). `ScanNext` `source=ipp`. Totals are forbidden. Device `application/ipp` is not CQRS. Meters stay `emit_image.ImagingDriver` / `capabilities.ImagingDriver`. Device ids are not tags.

**Why:** eSCL and TWAIN are not the only cameras. A series per scanner hides the office-wide rate.

**How:** `services/capture/ipp_scan.py`; `pytest tests/harness/test_capture_ipp.py`.

**Hash:** `a0dfa39aa38cee44f622dd72b61af63620004387`

## 2026-12-16 — Redis Streams bus omits payload meters

**What:** `RedisBusDriver` XADDs `{"json": payload}` onto the three `zte:` streams. `from_env` is Null without `ZTE_REDIS_URL` or without the redis package. Pytest injects a fake client. Meters stay `publish.BusDriver`. Payload ids and the URL host are not tags.

**Why:** Fan-out needs a live Streams impl without handlers importing Redis. Pytest must not boot Redis.

**How:** `bus.from_env`; `pytest tests/harness/test_bus.py`.

**Hash:** `9666563fa2be696ed27fade2a7ddbc7a68a4901c`

## 2026-12-16 — TWAIN Direct imaging omits device-id meters

**What:** `TwainDirectImagingDriver` pulls PNG over HTTPS JSON (`/privet/info`, session create/start/close). `ScanNext` `source=twain`. Totals are forbidden. Meters stay `emit_image.ImagingDriver` / `capabilities.ImagingDriver`. Device ids are not tags.

**Why:** eSCL is not the only camera. Device JSON is not CQRS. A series per scanner hides the office-wide rate.

**How:** `services/capture/twain.py`; `pytest tests/harness/test_capture_twain.py`.

**Hash:** `e48b1eb49143743163ab92328e837e53a0adfb18`

## 2026-12-16 — PublishImages counter-jobs omit set-id meters

**What:** Successful `PublishImages` also fans out `zte:counter-jobs` with `{kind: count, image_set_id}`. Set ids may sit in the payload. Meters stay `publish.BusDriver`. Bus failure does not unwind. Counters start at publish, not after occupancy agreement.

**Why:** Independent counters need a job without importing Redis. A series per image set hides the office-wide rate.

**How:** `fanout`; `pytest tests/harness/test_publish_images.py`.

**Hash:** `9ebbefb1ddbbaa038a925c3887aac13ac766ff16`

## 2026-12-16 — LoadCanaryEnvelope bus omits precinct

**What:** Successful `LoadCanaryEnvelope` fans out `zte:canary-tokens`. Payload is `{kind: hour, stuffed}`. Precinct and slip ids are not in the payload or meters. Meters stay `publish.BusDriver`. Bus failure does not unwind the envelope insert.

**Why:** Hourly token rate needs a job without importing Redis. A series per precinct hides the office-wide rate.

**How:** `fanout`; `pytest tests/harness/test_canary_claim.py`.

**Hash:** `4bf0fdf2cf38e95d6d1970e88dcd329829befb84`

## 2026-12-16 — PublishImages bus omits set id

**What:** Successful `PublishImages` fans out `zte:image-set-ready`. Meters stay `publish.BusDriver`. Set ids are not tags. Bus failure does not unwind the bulletin publish.

**Why:** Counters need a job without importing Redis. A series per image set hides the office-wide rate.

**How:** `fanout`; `pytest tests/harness/test_publish_images.py`.

**Hash:** `d083145b10cb821180c334b56abc0ffc75164ee0`

## 2026-12-16 — BusDriver publish meters omit payload ids

**What:** `publish` accepts three `zte:` stream names. Default is Null. Memory for pytest. Meters are `publish.BusDriver`. Stream names and payload ids are not tags.

**Why:** Redis Streams will change. Handlers must not import a Redis SDK. The bus is not a second CQRS API.

**How:** `services/bus/bus.py`; `pytest tests/harness/test_bus.py`.

**Hash:** `dfa7b628b887f230d51e81f622b08f551490c857`

## 2026-12-16 — RLA disagreement alerts omit ballot ids

**What:** Audit `RecordRLAComparison` paper splits and CVR mismatches send `ZTE.OfficialAlert` `disagreement`. Occupancy tamper shouts once. Payload has no sample or ballot ids. Push failure does not unwind.

**Why:** Paper vs CVR must shout. A series per sheet hides the office-wide rate. APNs is not an audit dependency.

**How:** `_official_alert`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `2b6725e7af7f7de809c9a9eee5b74011be592caa`

## 2026-12-16 — Write-in and occupancy tamper alerts omit ids

**What:** Human write-in splits and occupancy tamper send `ZTE.OfficialAlert` `disagreement`. Payload has no crop or set ids. Tamper shouts once. Push failure does not unwind.

**Why:** A silent majority on a write-in, or swapped occupancy bits, must shout. A series per crop hides the office-wide rate.

**How:** `_official_alert`; `pytest tests/harness/test_writein_http.py` `tests/harness/test_counting_http.py`.

**Hash:** `6f9f532e84a911c38f8ee011b194ba5d5e85209e`

## 2026-12-16 — Aliveness query meters omit voter id

**What:** `GET /queries/Aliveness` is official-only and returns a VRI-shaped `{alive}` body from `OracleDriver`. Meters are `query.Aliveness` and `alive.OracleDriver`. The voter id is not a tag.

**Why:** SSA/aliveness feeds will change. A series per voter hides the office-wide rate. Handlers must not import an aliveness SDK.

**How:** `oracle.alive`; `pytest tests/harness/test_oracle.py`.

**Hash:** `05ebe7cab620866e4841264270ee1a06f8b40974`

## 2026-12-16 — Scan disagreement alerts omit pair ids

**What:** Dual-scan mismatch sends `ZTE.OfficialAlert` `disagreement`. Payload has no pair id or PNG sha. Meters stay `send.NotificationDriver`. Push failure does not unwind.

**Why:** Cameras that disagree must shout. A series per sheet hides the office-wide rate.

**How:** `_official_alert` on `CommitImagePair` / `PairScanPasses`; `pytest tests/harness/test_dual_scan.py`.

**Hash:** `95329fdbe5d459f95a6d09606393aec4726039b4`

## 2026-12-16 — Counting official alerts omit set ids

**What:** `TriggerMulligan` and counter disagreement send `ZTE.OfficialAlert` (`mulligan` / `disagreement`). Payload has no set or ballot ids. Meters stay `send.NotificationDriver`. Push failure does not unwind.

**Why:** Officials need an out-of-band shout. A series per image set hides the office-wide rate. APNs is not a counting dependency.

**How:** `_official_alert`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `16adf7777a8c936d34acb13b30eb9a57306c542f`

## 2026-12-16 — Test-ballot commands omit wire meters

**What:** `CommitTestBallot` / `RevealTestBallot` go through `OracleDriver`. Reveal is 409 until `NoteImageCommitment` for that `U`. Ledger facts carry `commit_id`, not mark bits. Meters omit commit ids and ovals.

**Why:** Test-ballot oracles must not mix with walk-up canaries. The office must not self-grade the intent. Early reveal is the red-team twin.

**How:** `_commit_test_ballot` / `_reveal_test_ballot`; `pytest tests/harness/test_oracle.py`.

**Hash:** `2df2628784d5c44cd6f59e6373968856e4db6f93`

## 2026-12-16 — Eligibility query meters omit voter id

**What:** `GET /queries/Eligibility` is official-only and returns a VRI-shaped body from `OracleDriver`. Meters are `query.Eligibility` and `eligibility.OracleDriver`. The voter id is not a tag.

**Why:** SAVE/SSA will change. A series per voter hides the office-wide rate. Handlers must not import an eligibility SDK.

**How:** `create_app(oracle_driver=)`; `pytest tests/harness/test_oracle.py`.

**Hash:** `690074ac0604fd92b5f50caa6cd41cc95ef1c61b`

## 2026-12-16 — Registration sends ACKs without voter meters

**What:** After 3-of-5 `RegisterVoter` / `SoftDeleteVoter`, registration `send`s participation / provisional. Health names the inner driver. Push failure does not unwind. Meters stay `send.NotificationDriver`.

**Why:** The ACK is out-of-band. A series per voter hides the office-wide rate. Graylog/APNs must not be a command dependency.

**How:** `_notify_roll_ack`; `pytest tests/harness/test_notification.py`.

**Hash:** `64510178cc047d8d27fb80e80f0b03af4ba14120`

## 2026-12-16 — OracleDriver test-ballot stub omits ids

**What:** Eligibility and test-ballot commit/reveal go through `OracleDriver`. Meters are `method.OracleDriver`. Voter ids, commit ids, and mark bits are not tags. Reveal before image commitment fails.

**Why:** Office-run oracles self-grade the tests. Early reveal is the red-team twin.

**How:** `services/oracle/oracle.py`; `pytest tests/harness/test_oracle.py`.

**Hash:** `3fa80211b38a3c888001200206f8bcd93ca75154`

## 2026-12-16 — NotificationDriver ACK stub omits channel

**What:** `send` accepts `ZTE.PersonalViewAck` and `ZTE.OfficialAlert` only. Meters are `send.NotificationDriver`. Channel and voter ids are not tags. Ballot images and marks are rejected.

**Why:** A push that carries contest choices is a receipt and a coercion tool. The OS notification API will change.

**How:** `services/notification/notify.py`; `pytest tests/harness/test_notification.py`.

**Hash:** `82055c68694e5d42a31232003c64e9ad745f2101`

## 2026-12-16 — Live Fabric peer harness (skip if down)

**What:** `test_fabric_live.py` appends and queries through `http://127.0.0.1:7474` when the native lab is up. Connection refused skips.

**Why:** Mocked HTTP is not a peer. A laptop `up.sh` is the first live LedgerDriver.

**How:** `FabricLedgerDriver`; `pytest tests/harness/test_fabric_live.py`.

**Hash:** `4a891c9593b0077531491280e29ed7f933a6aa6c`

## 2026-12-16 — HTTP 5xx logs GELF without path

**What:** `observe_http` logs `{meter} {status}` at GELF level 3 on 5xx. 4xx is still only `{name}.error`. Path and ids stay off the line.

**Why:** Graylog should see crashes, not every missing query id.

**How:** `observe_http(..., log=)`; `pytest tests/harness/test_gelf.py`.

**Hash:** `fe361b914a015a2255e801767b59679d4a6c985c`

## 2026-12-16 — GELF LogDriver UDP to Graylog

**What:** `LogDriver.log` emits GELF 1.1 UDP. Default is Null. `ZTE_GELF_UDP=host:port` selects `GelfLogDriver`. Ids are not fields.

**Why:** Ops logs are not the bulletin. Graylog is a viewer. Export failure must not unwind a command.

**How:** `gelf.py`; `pytest tests/harness/test_gelf.py`.

**Hash:** `880ed1f0e2e6c50da68687df08a881965c72afdd`

## 2026-12-16 — LoadLabHopper command meter omits digest

**What:** `POST /commands/LoadLabHopper` records `command.LoadLabHopper`. PNG shas are not tags.

**Why:** Hopper loads must not fan out per camera file.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `f7619a7a255337f9137f81ebb0ffb1635a532ad3`

## 2026-12-16 — ImagingDriver capabilities error omits device

**What:** A failed `capabilities` counts `capabilities.ImagingDriver.error`. Device id is not a tag.

**Why:** Scanner capability faults are a rate, not a per-device series.

**How:** `ObservedImagingDriver`; `pytest tests/harness/test_lab_hopper.py`.

**Hash:** `1168c7ef755dd544f0a09564a53f352e3a3cc935`

## 2026-12-16 — BulletinBoardDriver publish error omits doc id

**What:** A failed `publish` counts `publish.BulletinBoardDriver.error`. Document ids are not tags.

**Why:** OpenSearch faults are a rate, not a series per public copy.

**How:** `ObservedBulletinBoard`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `d67973c4bcf2a0c1e214e213667754a13191ec24`

## 2026-12-16 — OccupancyDriver agreed_wire error omits ids

**What:** A failed `agreed_wire` counts `agreed_wire.OccupancyDriver.error`. Set and ballot ids are not tags.

**Why:** One-sheet lookups must not fan out per `U`.

**How:** `ObservedOccupancyDriver`; `pytest tests/harness/test_observed_occupancy.py`.

**Hash:** `7f99e354f5126e2e5ae7e9c8cc92d0ba395e2fb5`

## 2026-12-16 — PrecinctMirror query meter omits precinct

**What:** `GET /queries/PrecinctMirror` records `query.PrecinctMirror`. The precinct id is not a tag.

**Why:** Mirror lookups must not fan out per precinct.

**How:** `observe_http`; `pytest tests/harness/test_observability.py`.

**Hash:** `0a9f7a55f250dbd59a2894442af3a24245c7d595`

## 2026-12-16 — RecordCanaryClaim command meter omits bind

**What:** `POST /commands/RecordCanaryClaim` records `command.RecordCanaryClaim`. Coupon, `U`, and precinct are not tags.

**Why:** Canary claims must not fan out per slip.

**How:** `observe_http`; `pytest tests/harness/test_canary_claim.py`.

**Hash:** `ca2f2c05d18affc14e4ced44a70c6bfe8d9562a5`

## 2026-12-16 — ExpandRLASample command meter omits ids

**What:** `POST /commands/ExpandRLASample` records `command.ExpandRLASample`. Sample and set ids are not tags.

**Why:** Expansions must not fan out per sample.

**How:** `observe_http`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `a26af7e1f3050f24ffa3d71bfdc63851b2e31e13`

## 2026-12-16 — SubmitObserverReport command meter omits precinct

**What:** `POST /commands/SubmitObserverReport` records `command.SubmitObserverReport`. Precinct and party ids are not tags.

**Why:** Observer volume must not fan out per precinct.

**How:** `observe_http`; `pytest tests/harness/test_observer_report.py`.

**Hash:** `6b12d6f83e2e982a9988eed636c7a0fea8c0ce02`

## 2026-12-16 — PublishImages command meter omits set id

**What:** `POST /commands/PublishImages` records `command.PublishImages`. The set id is not a tag.

**Why:** Public copies must not fan out per image set.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `794048f9c64f35251c3e93074d3c5e5b6d1e1899`

## 2026-12-16 — ScanNext command meter omits digest

**What:** `POST /commands/ScanNext` records `command.ScanNext`. Digests and source names are not tags.

**Why:** Hopper empties must not fan out per file.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `1c151fe333477d70bca5136e12d0eef445d5517a`

## 2026-12-16 — OccupancyDriver get error omits set id

**What:** A failed occupancy get counts `agreed_wires.OccupancyDriver.error`. Set id is not a tag.

**Why:** Counting faults are a rate, not a per-set series.

**How:** `ObservedOccupancyDriver`; `pytest tests/harness/test_observed_occupancy.py`.

**Hash:** `32dbf664976b7bcf2c31bd8b11f491b7e523acf9`

## 2026-12-16 — ListCaptures and ScannerCapabilities query meters omit device

**What:** `GET /queries/ListCaptures` and `GET /queries/ScannerCapabilities` record `query.ListCaptures` / `query.ScannerCapabilities`. Device id is not a tag.

**Why:** Hopper inventory is one series, not a box per device.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `c26a23c9b28e65b9f674c15ecd3eb3a02e8475ab`

## 2026-12-16 — ObservedLedgerDriver soft_delete timer omits ids

**What:** `ObservedLedgerDriver.soft_delete` times `soft_delete.LedgerDriver`. Record ids are not tags.

**Why:** Soft-delete ink is latency, not a series per voter.

**How:** `ObservedLedgerDriver`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `b6e2c84a257b3a45132b5b3c1129bbd56bfc9a73`

## 2026-12-16 — CommitImagePair command meter omits sha

**What:** `POST /commands/CommitImagePair` records `command.CommitImagePair`. PNG shas are not tags.

**Why:** Dual-scan commits must not fan out per camera file.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `9fffc23645f987813761d39495a207c2ca8966c7`

## 2026-12-16 — RecordRLAComparison command meter omits ids

**What:** `POST /commands/RecordRLAComparison` records `command.RecordRLAComparison`. Sample and ballot ids are not tags.

**Why:** Paper reads must not fan out per sheet.

**How:** `observe_http`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `4447b02f13bcb139c9ecb8c1a44b02a37e1b08ab`

## 2026-12-16 — DrawRLASample command meter omits ids

**What:** `POST /commands/DrawRLASample` records `command.DrawRLASample`. Sample, set, and sheet ids are not tags.

**Why:** Draws must not fan out per sample.

**How:** `observe_http`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `234253204ccfbe30cf574fc0c1ea4bb328a6bfda`

## 2026-12-16 — RecordCounterReport command meter omits ids

**What:** `POST /commands/RecordCounterReport` records `command.RecordCounterReport`. Set and counter ids are not tags.

**Why:** Occupancy reports must not fan out per counter.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `c3349d18fb24af07c25bfd21c188879a842fa9a7`

## 2026-12-16 — CanaryEnvelopeStatus query meter omits precinct

**What:** `GET /queries/CanaryEnvelopeStatus` records `query.CanaryEnvelopeStatus`. Precinct id and hour are not tags.

**Why:** Envelope counts must not fan out per precinct-hour.

**How:** `observe_http`; `pytest tests/harness/test_canary_claim.py`.

**Hash:** `ff545be1a4d268154297084d642182051ed84b64`

## 2026-12-16 — PersonalStatus query meter omits voter id

**What:** `GET /queries/PersonalStatus?id=` records `query.PersonalStatus`. The voter id is not a tag.

**Why:** Ordinary ACK lookups must not fan out per person.

**How:** `observe_http`; `pytest tests/harness/test_observability.py`.

**Hash:** `915124033aafda917ab254cd440ba984a734ab66`

## 2026-12-16 — PublicAggregates query meter omits path

**What:** `GET /queries/PublicAggregates` records `query.PublicAggregates`. The path is not a tag.

**Why:** Public totals are one series.

**How:** `observe_http`; `pytest tests/harness/test_observability.py`.

**Hash:** `585565b9d9fc1de8106aa36e594280d7ebe1cbbe`

## 2026-12-16 — FirstNameFrequencies query meter omits id

**What:** `GET /queries/FirstNameFrequencies?id=` records `query.FirstNameFrequencies`. The query id is not a tag.

**Why:** Same cardinality rule as last-name frequencies.

**How:** `observe_http`; `pytest tests/harness/test_observability.py`.

**Hash:** `2e22bfccdd4126cdc2cf3dc5b7eefa45ac2b68ce`

## 2026-12-16 — ObserverReportIndex query meter omits precinct id

**What:** `GET /queries/ObserverReportIndex?id=` records `query.ObserverReportIndex`. The precinct id is not a tag.

**Why:** Observer index volume must not fan out per precinct.

**How:** `observe_http`; `pytest tests/harness/test_observer_report.py`.

**Hash:** `a0b6787d06ba28141447791c5dedd54b813eafe8`

## 2026-12-16 — CanaryPage query meter omits bind id

**What:** `GET /queries/CanaryPage?id=` records `query.CanaryPage`. The bind hash is not a tag.

**Why:** Canary pages must not fan out per coupon bind.

**How:** `observe_http`; `pytest tests/harness/test_canary_claim.py`.

**Hash:** `6a4de6ec87b2a019240297759b071b50b739d5c6`

## 2026-12-16 — PrecinctClose query meter omits path

**What:** `GET /queries/PrecinctClose` records `query.PrecinctClose`. The path is not a tag.

**Why:** Close is one series for the precinct, not a path tag.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `1a7bd4fedc7b6545fe2b56dc342c970846105801`

## 2026-12-16 — ImageSubstitution query meter omits sha

**What:** `GET /queries/ImageSubstitution?id=` records `query.ImageSubstitution`. The original PNG sha is not a tag.

**Why:** Canonical substitutions must not fan out per camera file.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `df9dc78db4831e99ded59de1b8f8db90848f326a`

## 2026-12-16 — BadSheetSignature query meter omits ids

**What:** `GET /queries/BadSheetSignature?id=` records `query.BadSheetSignature`. Sheet ids are not tags.

**Why:** Forged QR detections must not fan out per printed code.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `064b31745f7ddf4b8d070260f8b69dae50235353`

## 2026-12-16 — DuplicateSheetEvent query meter omits U

**What:** `GET /queries/DuplicateSheetEvent?id=` records `query.DuplicateSheetEvent`. Sheet `U` is not a tag.

**Why:** Duplicate paper must not fan out per printed code.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `5d91bca5e8acdf5a5c7ff6fd85e521a6e3249d4d`

## 2026-12-16 — StrayMarkEvent query meter omits sha

**What:** `GET /queries/StrayMarkEvent?id=` records `query.StrayMarkEvent`. The PNG sha is not a tag.

**Why:** Margin ink detections must not fan out per image.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `dab8ebbd7533f06b67d0f5e408135425a29c81aa`

## 2026-12-16 — PublishedImageSet query meter omits set id

**What:** `GET /queries/PublishedImageSet?id=` records `query.PublishedImageSet`. The set id is not a tag.

**Why:** Public copies must not fan out per image set.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `0486946c93a50edafc5429058b638efc0709300d`

## 2026-12-16 — ImageSet query meter omits path

**What:** `GET /queries/ImageSet` records `query.ImageSet`. The path is not a tag.

**Why:** The capture inventory is one series.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `4448a71480cd9279a68f665ebd4f40560f08e63e`

## 2026-12-16 — CounterDisagreement query meter omits set id

**What:** `GET /queries/CounterDisagreement?id=` records `query.CounterDisagreement`. The set id is not a tag.

**Why:** Triple splits must not fan out per image set.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `849c19875da026e03bce57335d96a3364d270e26`

## 2026-12-16 — RLAPaperDisagreement query meter omits ids

**What:** `GET /queries/RLAPaperDisagreement?id=` records `query.RLAPaperDisagreement`. Sample and ballot ids are not tags.

**Why:** Split paper readers must not fan out per sheet.

**How:** `observe_http`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `7da1896eb4d30f740e5a0c576a2e66c0715aa3d0`

## 2026-12-16 — healed soft_delete PartitionedLedgerDriver timer omits ids

**What:** After `heal()`, `soft_delete` times `soft_delete.PartitionedLedgerDriver`. Refuse stays a count. Record ids are not tags.

**Why:** Successful ink is latency. Partition is a rate. Cardinality still forbids ids.

**How:** `PartitionedLedgerDriver.soft_delete`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `8ba9423ca21e5d27d0d0de43ac849e44b347a0f0`

## 2026-12-16 — handlers do not import Grafana

**What:** Pytest walks `services/` and forbids `import grafana`. Timer dashboard JSON is still allowed under `infra/`.

**Why:** Handlers talk ObservabilityDriver. Grafana is a viewer.

**How:** `test_grafana_timers.py`; `pytest tests/harness/test_grafana_timers.py`.

**Hash:** `ac710f3b94b55d755c866d801a824d7b25161f04`

## 2026-12-16 — OccupancyTamper query 200 omits set id

**What:** A found tamper still records `query.OccupancyTamper` without the set id.

**Why:** Success path cardinality is the same bug as 404.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `ccb09baa59b0019b07f16e4e71581032885691a8`

## 2026-12-16 — OTLP timer POST includes m5_rate and m15_rate

**What:** `OtlpObservabilityDriver.time` POSTs `m5_rate` and `m15_rate` with `p95` and `m1_rate`.

**Why:** Dropwizard Timers export the 1/5/15 load averages, not only the 1-minute rate.

**How:** `OtlpObservabilityDriver`; `pytest tests/harness/test_observability.py`.

**Hash:** `b589bea85063305baae28a57b4d15b7f977734fe`

## 2026-12-16 — ImagingDriver emit error count omits device id

**What:** A failed `emit_image` counts `emit_image.ImagingDriver.error`. Device id is not a tag.

**Why:** Scanner faults are a rate, not a per-device series.

**How:** `ObservedImagingDriver`; `pytest tests/harness/test_lab_hopper.py`.

**Hash:** `9c8d2297244ef681f96af0b11789fd0b83d294df`

## 2026-12-16 — RecordVirtualShuffle command meter omits ids

**What:** `POST /commands/RecordVirtualShuffle` records `command.RecordVirtualShuffle`. Set and counter ids are not tags.

**Why:** Shuffle attestations must not fan out per counter.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `239d55680637d5008b55a0c1a50e4ec05d7546a0`

## 2026-12-16 — RLADiscrepancy query meter omits ids

**What:** `GET /queries/RLADiscrepancy?id=` records `query.RLADiscrepancy`. Sample and ballot ids are not tags.

**Why:** Paper≠CVR volume must not fan out per ballot.

**How:** `observe_http`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `ff3c157ff437d49616e65584d738fbf58e31a788`

## 2026-12-16 — RLASampleBias query meter omits set id

**What:** `GET /queries/RLASampleBias?id=` records `query.RLASampleBias`. The set id is not a tag.

**Why:** Bias detections must not fan out per sample.

**How:** `observe_http`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `9039b1f23df1024ec644cdb0158cdd7e8480d6ec`

## 2026-12-16 — Grafana timer dashboard charts OTLP p95

**What:** `zte-timers.json` charts `zte_timer_p95` / `m1_rate` on `zte-otlp`. It is not the OpenSearch bulletin.

**Why:** p95 lives on ObservabilityDriver Timers. Occupancy JSON is not latency.

**How:** `zte-timers.json`; `pytest tests/harness/test_grafana_timers.py`.

**Hash:** `4afe02e447625c10612369e7d0a10a7bc767deda`

## 2026-12-16 — partitioned append times; refuse stays a count

**What:** Healed `PartitionedLedgerDriver.append` times `append.PartitionedLedgerDriver`. Partition refuse stays `partition.LedgerDriver` count.

**Why:** A refuse is an event. A successful write is a Timer.

**How:** `ledger_driver.py`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `4f9d6b200db1b0ce770488d6ceaeec24018a18cd`

## 2026-12-16 — TriggerMulligan command meter omits set id

**What:** `POST /commands/TriggerMulligan` records `command.TriggerMulligan`. The image set id is not a tag.

**Why:** Mulligan commands must not fan out per set.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `557ceed34f55f297440e53e3f29d929b8c36cdad`

## 2026-12-16 — eSCL capabilities.ImagingDriver omits device id

**What:** `capabilities.ImagingDriver` times the eSCL capabilities GET. Device id is not a tag.

**Why:** Scanner make/model must not become a metric series.

**How:** `observe_imaging`; `pytest tests/harness/test_capture_escl.py`.

**Hash:** `dce3645180c6ee5da3eed1dc970dd4fab37b33e9`

## 2026-12-16 — PrintDriver submit error count omits printer id

**What:** Unknown printer / `lp` fail counts `submit_pdf.PrintDriver.error`. Printer id is not a tag.

**Why:** Spool failures are a rate, not a per-queue series.

**How:** `ObservedPrintDriver`; `pytest tests/harness/test_print_ipp.py`.

**Hash:** `7bf57a1008a9bd5f33bc08148ea8282e03fbf73d`

## 2026-12-16 — RLASample query meter omits ids

**What:** `GET /queries/RLASample?id=` records `query.RLASample`. Sample and set ids are not tags.

**Why:** RLA query volume must not fan out per sample.

**How:** `observe_http`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `493535a7505c85976f1f13eda232fb5e14a02b10`

## 2026-12-16 — WriteInDisagreement query meter omits crop id

**What:** `GET /queries/WriteInDisagreement?id=` records `query.WriteInDisagreement`. Crop ids are not tags.

**Why:** Split write-ins must not fan out per crop.

**How:** `observe_http`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `c0980e2b8a4b5df62fab45b8fae492955f754463`

## 2026-12-16 — WriteInMarks query meter omits crop id

**What:** `GET /queries/WriteInMarks?id=` records `query.WriteInMarks`. The crop id is not a tag.

**Why:** Human write-in volume must not fan out per crop.

**How:** `observe_http`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `47991752dc0b35e4e1b27bf783cd5a835c54e28a`

## 2026-12-16 — audit OccupancyTamper query error omits set id

**What:** Audit `GET /queries/OccupancyTamper` 404 counts `query.OccupancyTamper.error` without the set id.

**Why:** Counting already omits it. Audit must not grow a second series.

**How:** `observe_http`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `e60abfe3ba1f6001c898be7116060c54a6f6c39a`

## 2026-12-16 — LCD does not decode JPEG

**What:** Shared C++ LCD stays hash + rectangle copy. JPEG from a platen is capture, not a common rasterizer.

**Why:** A shared JPEG decode is a common-mode pixel pipeline. Three counters that share libjpeg are one counter.

**How:** `lcd.cpp`; `pytest tests/harness/test_lcd_sha256.py`.

**Hash:** `bdb634569f35fd8933866884dae90cebe6d15f51`

## 2026-12-16 — OccupancyTamper query error omits set id

**What:** `GET /queries/OccupancyTamper` 404 counts `query.OccupancyTamper.error`. The set id is not a tag.

**Why:** Tamper volume must not fan out per image set.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `cfe0bb772c6bd9d6d575bee00dc8ced951e1c0d3`

## 2026-12-16 — Grafana notes p95 lives on ObservabilityDriver

**What:** Bulletin dashboard text says p95/m1_rate are Timers on OTLP, not OpenSearch JSON.

**Why:** Charting a public copy as latency hides the histogram.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `8124836d16b74822210c7519a4c59716fa464044`

## 2026-12-16 — VirtualShuffle query meter omits ids

**What:** `GET /queries/VirtualShuffle?id=` records `query.VirtualShuffle`. Set and counter ids are not tags.

**Why:** Shuffle attestations must not fan out per counter.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `44e95f720dbae82839d015a528573ec8ed33966c`

## 2026-12-16 — Mulligan query meter omits set id

**What:** `GET /queries/Mulligan?id=` records `query.Mulligan`. The image set id is not a tag.

**Why:** Mulligan volume must not fan out per set.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `d19d2cf1bf210cba6cc2d93591d31e7cdd07fabd`

## 2026-12-16 — ImagingDriver time() meters

**What:** `ObservedImagingDriver` times `emit_image.ImagingDriver`. Capture installs the wrap. Digests are not tags.

**Why:** Scan latency is a camera timer, not a per-device series.

**How:** `observe_imaging`; `pytest tests/harness/test_lab_hopper.py`.

**Hash:** `36a0cd0e48b47961a28a0eab6708b39c1e07b450`

## 2026-12-16 — registration wraps PrintDriver

**What:** `create_app` installs `ObservedPrintDriver`. Health still names the inner queue.

**Why:** A wrapper only pytest constructed is theater.

**How:** `observe_print`; `pytest tests/harness/test_print_ipp.py`.

**Hash:** `38a8fc65cce412e3a0cb4ff2e6fa96c07b173f42`

## 2026-12-16 — PrintDriver time() meters

**What:** `ObservedPrintDriver` names meters `submit_pdf.PrintDriver` and `list_printers.PrintDriver`. Job ids are not tags.

**Why:** Spool latency is a timer, not a job-id series.

**How:** `print_ipp.py`; `pytest tests/harness/test_print_ipp.py`.

**Hash:** `79c056b706a8a9469d921bb3c9df4d7e82832618`

## 2026-12-16 — registration wraps Fabric with ObservedLedgerDriver

**What:** `create_app` wraps the Fabric port as `append.LedgerDriver`. Fact ids are not tags.

**Why:** Gateway invoke meters are not a substitute for the LedgerDriver port.

**How:** `observe_ledger`; `pytest tests/harness/test_fabric_ledger.py`.

**Hash:** `034645faa3e16514e7dc0a24ae1324e88841b5dc`

## 2026-12-16 — OTLP time() posts p95 and m1_rate

**What:** `OtlpObservabilityDriver.time` keeps a Timer and POSTs `p95`, `m1_rate`, `duration_ns`. Tags still have no ids.

**Why:** A duration without the histogram is a stopwatch, not a Timer.

**How:** per-name `Timer`; `pytest tests/harness/test_observability.py`.

**Hash:** `903c03405c89cbb98b7978badd45e614337edbb5`

## 2026-12-16 — Dropwizard 1/5/15 EWMA rates

**What:** Timer snapshots include `m1_rate` / `m5_rate` / `m15_rate`. One 5s tick, UNIX-load-average alphas. Pytest calls `tick()` instead of sleeping.

**Why:** A histogram without a rate meter is half a Dropwizard Timer.

**How:** `dw_timer.Meter`; `pytest tests/harness/test_dw_timer.py`.

**Hash:** `3b6772e69d6358ad50fb5ca9397b6beb1628c8df`

## 2026-12-16 — Dropwizard time() histogram plus rate

**What:** `ObservabilityDriver.time` is a Dropwizard Timer: decaying reservoir + count. p95 uses `q*(n+1)` so it stays at max until 20 samples. HTTP 4xx/5xx also `count({name}.error)`.

**Why:** p95 latency is the operational heads-up. A counter is not a histogram.

**How:** `dw_timer.py` crib of metrics-core 4.2; `pytest tests/harness/test_dw_timer.py tests/harness/test_observability.py`.

**Hash:** `3c8f0fdc59d4a163b8a1c7ec2dbd6d091b3445f5`

## 2026-12-16 — CounterAgreement query meter omits set id

**What:** `GET /queries/CounterAgreement?id=` records `query.CounterAgreement`. The image set id is not a tag.

**Why:** Agreement volume must not fan out per set.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `e6ee4486c837068b96b0b72e5ccb7207208bd28f`

## 2026-12-16 — OccupancyWires query meter omits set id

**What:** `GET /queries/OccupancyWires?id=` records `query.OccupancyWires`. The image set id is not a tag.

**Why:** RLA lookup volume must not fan out per set.

**How:** `observe_http`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `bfa06e5b52f94badda1bc61cbaf25a46edebb056`

## 2026-12-16 — Capture wraps ObjectStoreDriver

**What:** Capture `create_app` installs `observe_store`. PUT/GET `/objects` count `put.ObjectStoreDriver` / `get.ObjectStoreDriver` without the digest.

**Why:** The wrapper was only a unit test.

**How:** `observe_store`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `2eda450aa3cc4609efa661d51876ad0e526c5941`

## 2026-12-16 — ObservedObjectStore method.op meters

**What:** `put.ObjectStoreDriver` / `get.ObjectStoreDriver`. SHA-256 digests are not tags.

**Why:** Content-addressed ids would explode cardinality and leak PNG hashes.

**How:** `ObservedObjectStore`; `pytest tests/harness/test_observed_object_store.py`.

**Hash:** `69000ba37f52c4918369c8372ba628e00fc97942`

## 2026-12-16 — Occupancy from_env wraps when obs is set

**What:** `occupancy.from_env(obs)` returns `ObservedOccupancyDriver`. Unset obs still returns naked Memory.

**Why:** Audit live `ZTE_COUNTING_URL` must meter without a second constructor.

**How:** `from_env(obs)`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `951b6a63cf4e04f131e37428816c24351c259103`

## 2026-12-16 — Registration stamps Fabric observability

**What:** `create_app` sets `FabricLedgerDriver.obs` so invoke meters fire on RegisterVoter. Names stay off the series.

**Why:** A driver constructed without obs was a silent gateway.

**How:** stamp `obs` before `attach_fabric`; `pytest tests/harness/test_fabric_ledger.py`.

**Hash:** `6d592e4fb7be831088a069d09f0847d6578425b7`

## 2026-12-16 — Services wrap BulletinBoardDriver

**What:** Registration, capture, counting, and audit install `observe_board`. Publish meters `publish.BulletinBoardDriver` without document ids.

**Why:** Four copies of a naked MemoryBulletinBoard would hide the hot path.

**How:** `observe_board`; `pytest tests/harness/test_bulletin_board.py tests/harness/test_counting_http.py`.

**Hash:** `eadc23efeb5e311bd101c0d902295a7b2a5aa974`

## 2026-12-16 — Audit wraps OccupancyDriver

**What:** Audit `create_app` wraps occupancy. `GET OccupancyWires` records `agreed_wires.OccupancyDriver` without the set id.

**Why:** RLA reads must be countable the same way counting writes are.

**How:** `observe_occupancy`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `49521a5f9d75d6940479a30b9d09cb42702c6363`

## 2026-12-16 — Counting wraps OccupancyDriver

**What:** Counting `create_app` wraps occupancy in `ObservedOccupancyDriver`. Agreement writes `put_agreed.OccupancyDriver` with no set id.

**Why:** The wrapper was only a pytest object.

**How:** `observe_occupancy`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `7c0d0df0a4339d14ffca023745039e52c5e8fb91`

## 2026-12-16 — Occupancy put meters

**What:** `ObservedOccupancyDriver` forwards `put_agreed` / `put_disagreed` as `put_agreed.OccupancyDriver`. Image-set ids are not tags.

**Why:** Counting writes occupancy; a read-only wrapper cannot wrap the live port.

**How:** `occupancy.py`; `pytest tests/harness/test_observed_occupancy.py`.

**Hash:** `c443c28b95852f524daaffe4e13d46076f6489dd`

## 2026-12-16 — ScanDisagreement query meter omits pair id

**What:** `GET /queries/ScanDisagreement?id=` records `query.ScanDisagreement`. The pair id is not a tag.

**Why:** Dual-scan volume must not fan out per pair.

**How:** `observe_http`; `pytest tests/harness/test_capture_http.py`.

**Hash:** `b25620b1d792106b4883725307890499be87df11`

## 2026-12-16 — Fabric gateway invoke meter

**What:** Fabric gateway calls count `invoke.FabricLedgerDriver` / `query.FabricLedgerDriver`. Fact ids are not tags.

**Why:** The HTTP gateway is a second Micrometer boundary below `append.LedgerDriver`.

**How:** optional observability on `FabricLedgerDriver`; `pytest tests/harness/test_fabric_ledger.py`.

**Hash:** `a0c10f05f9315b9fbcc101fc24b53697a74a547f`

## 2026-12-16 — Partition nemesis meter

**What:** `PartitionedLedgerDriver` counts `partition.LedgerDriver` when it refuses. Record ids are not tags.

**Why:** A silent 409 without a meter is an office shouting in a closet.

**How:** optional `obs`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `85b59b994820becb0bda742165f32e9aba144795`

## 2026-12-16 — Capture GET no-store

**What:** Capture GET responses send `Cache-Control: no-store`, same as registration, counting, and audit.

**Why:** A cached ImageSet or disagreement would hide a DETECTED row.

**How:** capture middleware; `pytest tests/harness/test_capture_http.py`.

**Hash:** `c9aea1ced6d972788b991b5bc10b5de2670f1983`

## 2026-12-16 — OTLP posts method.op meter names

**What:** `OtlpObservabilityDriver.count` POSTs `{name, n, tags}` to `/v1/metrics`. Failures do not unwind paper.

**Why:** A Null live sink is theater once `ZTE_OTLP_URL` is set.

**How:** httpx POST, no OTel SDK; `pytest tests/harness/test_observability.py`.

**Hash:** `13d2c07c763e472867465b74f7d5ea8325ec629d`

## 2026-12-16 — ObservedBulletinBoard method.op meters

**What:** Bulletin publish/latest meter as `publish.BulletinBoardDriver`. Document ids are not tags.

**Why:** A public copy still has a hot path; ids must not be series.

**How:** `ObservedBulletinBoard`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `0d2b4f59c35962d0f26bb24fd482e145ca336d70`

## 2026-12-16 — ObservedOccupancyDriver method.op meters

**What:** Occupancy reads meter as `agreed_wire.OccupancyDriver`. Ballot ids are not tags.

**Why:** RLA lookup volume must be countable without leaking `U`.

**How:** `ObservedOccupancyDriver`; `pytest tests/harness/test_observed_occupancy.py`.

**Hash:** `8f02e826cbfa829a719650ca795717ab4e3a0baa`

## 2026-12-16 — ObservedLedgerDriver method.op meters

**What:** `ObservedLedgerDriver` names meters `append.LedgerDriver` and kin. Fact ids are not tags.

**Why:** CQRS HTTP is not the only Micrometer boundary.

**How:** wrap any `LedgerDriver`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `e331980d83e0f9caba89b9b9b35288e4ba87066d`

## 2026-12-16 — Fabric list_facts is invoke order

**What:** Fabric mock `list_facts` follows invoke sequence when `issued_at` clocks lie.

**Why:** Duck already did; Fabric still needed the Jepsen clock-skew check.

**How:** `_FabricGateway.order`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `cf8278113af5ea851e9a6a781f3814903a766a75`

## 2026-12-16 — CQRS meters are method.op

**What:** One `observe_http` middleware names meters `command.{Op}` / `query.{Op}`. Handlers do not count. Path and ids are not series.

**Why:** `zte.http` plus a path tag hides the operation and fans out on ids.

**How:** `observability.cqrs_meter`; four services share it; `pytest tests/harness/test_observability.py`.

**Hash:** `aef9cae62bec6ed058786c3dc5508585c4cc1bf0`

## 2026-12-16 — PartitionedLedgerDriver wraps Fabric

**What:** `PartitionedLedgerDriver` takes any `LedgerDriver`. Fabric mock refuses append and soft-delete until heal; `list_facts` stays the endorsed sequence.

**Why:** A Duck-only nemesis is a fake partition of a fake ledger.

**How:** `LedgerDriver` Protocol; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `8664b04261bf6d11ebcea412e3317fcb96477c57`

## 2026-12-16 — Jepsen concurrent Fabric soft-delete

**What:** Eight concurrent `soft_delete` calls against `FabricLedgerDriver` on a thread-safe gateway mock keep every attribution.

**Why:** Duck passing Jepsen does not prove Fabric invoke is append-only under races.

**How:** `_FabricGateway`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `03eaaea366273f94745d7f7596ebddaa8c98bb8d`

## 2026-12-16 — Fabric append idempotency key

**What:** `FabricLedgerDriver.append` sends `idempotency_key` on invoke. Same key, same tx.

**Why:** Duck retries were idempotent; Fabric retries could dual-write.

**How:** `fabric_ledger.py`; `pytest tests/harness/test_fabric_ledger.py`.

**Hash:** `86f6fc8d591e59c992ed2f8f9ed9625421210aeb`

## 2026-12-16 — Grafana ScanDisagreement panel

**What:** Public bulletin dashboard counts `ZTE.ScanDisagreement` from OpenSearch.

**Why:** Naming camera mismatch in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `3a1fa0a43de1a042281be9ea2b5355e8a1554c9f`

## 2026-12-16 — Publish ScanDisagreement

**What:** Dual-scan mismatch publishes `ZTE.ScanDisagreement` on the bulletin. Public copy is hashes and `pair_id`, not wires.

**Why:** Camera disagreement that only 409s is a private shout.

**How:** capture `CommitImagePair`; `pytest tests/harness/test_dual_scan.py`.

**Hash:** `93866e628a5a65674a54258de6d9d724feb038d6`

## 2026-12-16 — ImageSubstitution query

**What:** `GET /queries/ImageSubstitution?id=` returns the cleaned-hash record. Id is original or cleaned PNG SHA-256. Camera bytes stay off this query.

**Why:** Substitutions lived only on ImageSet.

**How:** capture `app.py`; `pytest tests/harness/test_stray_marks.py`.

**Hash:** `be690384ceb60718e97fe459a3b737ff276e1669`

## 2026-12-16 — BadSheetSignature query

**What:** `GET /queries/BadSheetSignature?id=` returns a forged issue QR. Id is PNG SHA-256 or printed `U`.

**Why:** Poison signatures lived only on ImageSet.

**How:** capture `app.py`; `pytest tests/harness/test_poison_pack.py`.

**Hash:** `f5138533c7e20c196fe43e2be440d7a5721fae7b`

## 2026-12-16 — DuplicateSheetEvent query

**What:** `GET /queries/DuplicateSheetEvent?id=` returns a stuffed second sheet. Id is printed `U`.

**Why:** Poison lived only on ImageSet.

**How:** capture `app.py`; `pytest tests/harness/test_capture_attacks.py`.

**Hash:** `954130603e87df31f7c81d0e1f9fc60c854b2488`

## 2026-12-16 — StrayMarkEvent query

**What:** `GET /queries/StrayMarkEvent?id=` returns ink outside selection regions. Id is the PNG SHA-256.

**Why:** A stray listed only on ImageSet is not a named query.

**How:** capture `app.py`; `pytest tests/harness/test_stray_marks.py`.

**Hash:** `4afea5b6374bdee78a4fe6eb1dd24b8d96b540a8`

## 2026-12-16 — ScanDisagreement query

**What:** `GET /queries/ScanDisagreement?id=` returns a dual-scan mismatch. Id is `pair_id`. Omit id for the latest.

**Why:** A 409 without a query is a private shout.

**How:** capture `app.py`; `pytest tests/harness/test_dual_scan.py`.

**Hash:** `102b78a64a160ede41aa782778f4b82f1b5d4e76`

## 2026-12-16 — Jepsen partition refuses soft-delete

**What:** `PartitionedLedgerDriver` raises `PartitionError` on `soft_delete` until heal. History is not rewritten.

**Why:** A partition that only blocked append could still hide a roll change.

**How:** `ledger_driver.py`; `pytest tests/harness/test_jepsen_ledger.py`.

**Hash:** `7f21390cc922f99086d0f6de3fa0adbe59ed80b3`

## 2026-12-16 — Mulligan bulletin ids per stamp

**What:** Bulletin `_id` for `ZTE.Mulligan` includes `recorded_at`. Two decisions on one set do not overwrite.

**Why:** Image-set-only keys hid the first government decision.

**How:** `bulletin_doc_id`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `9ac085b503e4579a9e58bec444629cca026cc89a`

## 2026-12-16 — Grafana VirtualShuffle panel

**What:** Public bulletin dashboard counts `ZTE.VirtualShuffle` from OpenSearch.

**Why:** Naming attested permutations in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `a96eb2c736cd45f87963f150c9fb6cbeabf32530`

## 2026-12-16 — Grafana ObserverReportIndex panel

**What:** Public bulletin dashboard counts `ZTE.ObserverReportIndex` from OpenSearch. Never shows `text`.

**Why:** Naming observer counts in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `24aa962e83c9bd9bab03a3b7e32ebfa9756ca31f`

## 2026-12-16 — Grafana PublishedImageSet panel

**What:** Public bulletin dashboard counts `ZTE.PublishedImageSet` from OpenSearch.

**Why:** Naming published hashes in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `07c6f4a9ed00e863a0551e9b96bc457ac7bbb24c`

## 2026-12-16 — PublishedImageSet query

**What:** `GET /queries/PublishedImageSet?id=` returns the public cleaned-hash index. Omit id for the latest set.

**Why:** Publishing hashes without a CQRS read left the list on the bulletin only.

**How:** capture `app.py`; `pytest tests/harness/test_publish_images.py`.

**Hash:** `c9d8b7955f9e8a5f82fd0fd8aca529d381c6b033`

## 2026-12-16 — Grafana Mulligan panel

**What:** Public bulletin dashboard counts `ZTE.Mulligan` from OpenSearch.

**Why:** Naming a government decision in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `c0c6ed6d53d0a5634419dd0d62b0d5a4bb6f05c3`

## 2026-12-16 — Grafana CounterDisagreement panel

**What:** Public bulletin dashboard counts `ZTE.CounterDisagreement` from OpenSearch.

**Why:** Naming a triple split in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `c1e63935ae3615d80d57fc8347da7b2459e9f5c8`

## 2026-12-16 — Grafana RLAPaperDisagreement panel

**What:** Public bulletin dashboard counts `ZTE.RLAPaperDisagreement` from OpenSearch.

**Why:** Naming split paper readers in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `4f0cf1b4ff1fcce330f574576099add8f31d5c20`

## 2026-12-16 — Grafana WriteInDisagreement panel

**What:** Public bulletin dashboard counts `ZTE.WriteInDisagreement` from OpenSearch.

**Why:** Naming split humans in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `9a05802fb5afe57cd32c294a0772631f6b1dd9c6`

## 2026-12-16 — Grafana RLADiscrepancy panel

**What:** Public bulletin dashboard counts `ZTE.RLADiscrepancy` from OpenSearch.

**Why:** Naming paper≠CVR in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `34e75731e0bcd259968181735a27d5d6bb0d4b05`

## 2026-12-16 — Grafana RLASampleBias panel

**What:** Public bulletin dashboard counts `ZTE.RLASampleBias` from OpenSearch.

**Why:** Naming biased-RLA in markdown is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `9e27d7a449108448ef107f18d88bc8f4c1338b10`

## 2026-12-16 — Grafana OccupancyTamper panel

**What:** Public bulletin dashboard counts `ZTE.OccupancyTamper` from OpenSearch, not markdown-only.

**Why:** Naming the type in a text panel is not a query.

**How:** `zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `40d90e3485cc23e48157be8e4a584b75012df3e7`

## 2026-12-16 — RLA bulletin ids per sheet

**What:** Bulletin `_id` for RLA discrepancy and paper split includes `ballot_id`. Two sheets in one sample do not overwrite.

**Why:** Sample-only keys hid the first mismatch.

**How:** `bulletin_doc_id`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `7f81865394616187d578576f2bf538db5e55f95f`

## 2026-12-16 — ObserverReportIndex query

**What:** `GET /queries/ObserverReportIndex` returns precinct/party counts. Optional id is precinct. Never returns `text`.

**Why:** Public observer grain lived only on the bulletin.

**How:** audit `app.py`; `pytest tests/harness/test_observer_report.py`.

**Hash:** `31aa01ca381adfd273d2ebd0f3c5c04c028ae6d1`

## 2026-12-16 — RLAPaperDisagreement query

**What:** `GET /queries/RLAPaperDisagreement?id=` returns split paper readers. Id is `sample_id:ballot_id` or the sheet `U`.

**Why:** A 409 without a query is a private shout.

**How:** audit `app.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `5e428d0dba24c422e555e48c04f665312ffce739`

## 2026-12-16 — RLADiscrepancy query

**What:** `GET /queries/RLADiscrepancy?id=` returns paper≠CVR. Id is `sample_id:ballot_id` or the sheet `U`.

**Why:** A 409 without a query is a private shout.

**How:** audit `app.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `7e8eef451d93d3da28ea16f2819eb595d5d18356`

## 2026-12-16 — CounterDisagreement query

**What:** `GET /queries/CounterDisagreement?id=` returns the stored triple split.

**Why:** Nesting the detection under CounterAgreement hid the named query.

**How:** counting `app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `fb840c7553b64674254bfeba976fd0ef31678c15`

## 2026-12-16 — WriteInMarks query

**What:** `GET /queries/WriteInMarks?id=` returns the human resolution for a crop. Split crops have `choice` null.

**Why:** Recording marks without a read left the agreed name on the command response only.

**How:** counting `app.py`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `39828ac40de98404f932eca69a590790b4e76675`

## 2026-12-16 — WriteInDisagreement query

**What:** `GET /queries/WriteInDisagreement?id=` returns the stored human split. Id is the crop id.

**Why:** A 409 without a query is a private shout.

**How:** counting `app.py`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `ac259abf11939680ed3826fdc56f11e96975275a`

## 2026-12-16 — RLASampleBias query

**What:** `GET /queries/RLASampleBias?id=` returns the stored biased-sample detection.

**Why:** A 409 without a query is a private shout.

**How:** audit `app.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `c073b0b6074f1b76e9f02a699d5c995ca60d006a`

## 2026-12-16 — VirtualShuffle bulletin ids per counter

**What:** Bulletin `_id` for `ZTE.VirtualShuffle` includes `counter_id`. Two stacks on one set do not overwrite.

**Why:** Image-set-only keys hid C++ when Go attested.

**How:** `bulletin_doc_id`; `pytest tests/harness/test_bulletin_board.py tests/harness/test_counting_http.py`.

**Hash:** `390eb2e129f3c1ab3f8b9b9ddb534bf3c1dd6161`

## 2026-12-16 — C++ LCD copy-rect

**What:** Shared C++ LCD copies a packed grayscale rectangle to P5 PGM. No oval classification.

**Why:** Counters may share geometry extraction. They must not share mark decisions.

**How:** `zte-lcd --copy-rect`; `pytest tests/harness/test_lcd_sha256.py`.

**Hash:** `355f40fa7b47f27c7e98ac757c95122690fccb2d`

## 2026-12-16 — OccupancyTamper query

**What:** `GET /queries/OccupancyTamper?id=` returns the stored detection. Repeat 409s keep the first `detected_at`.

**Why:** A bulletin shout without a CQRS read is still rumor.

**How:** audit and counting `app.py`; `pytest tests/harness/test_rla_sample.py tests/harness/test_counting_http.py`.

**Hash:** `85bf03b79ff563738d91fb627d31c243a124c69e`

## 2026-12-16 — OccupancyWires vs agreement digest

**What:** `GET OccupancyWires` 409 `occupancy_tamper` when live wires no longer match `CounterAgreement.occupancy_sha256`. Publishes `ZTE.OccupancyTamper`.

**Why:** Agreement can be true while someone swaps the occupancy map.

**How:** counting `app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `03d37e7630cf5c44cc831d1a824fa44d03a1c54d`

## 2026-12-16 — C++ LCD file SHA-256

**What:** Shared C++ LCD prints SHA-256 of stored file bytes. No oval classification.

**Why:** Counters may share hashing. They must not share mark decisions.

**How:** `services/counters/lcd/`; `pytest tests/harness/test_lcd_sha256.py`.

**Hash:** `baad74ab16fe434738be6618c082137f9e018408`

## 2026-12-16 — Bulletin ids per image set

**What:** Bulletin `_id` includes `image_set_id` (or sample/crop id). Two occupancy sets no longer overwrite. `latest(type)` remains the last write.

**Why:** One OccupancyWires document for the county hid every other set.

**How:** `bulletin_doc_id`; `pytest tests/harness/test_bulletin_board.py`.

**Hash:** `5db89b377c850a99407f02f77bc3ab36aecb1f77`

## 2026-12-16 — Mulligan query

**What:** `GET /queries/Mulligan?id=` returns the recorded government decision for an image set.

**Why:** A public mulligan that cannot be queried is rumor.

**How:** counting `app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `93b52afe41e32a670ea96cb5b3ec0b6dff0061b3`

## 2026-12-16 — VirtualShuffle query

**What:** `GET /queries/VirtualShuffle?id=` returns the attested permutation. Id is `image_set_id:counter_id` or the image set.

**Why:** Publishing shuffle on the bulletin is not enough if CQRS has no read.

**How:** counting `app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `d3427f7ebee96b1045d5d37e397ad473e91e363e`

## 2026-12-16 — Grafana occupancy and RLA panels

**What:** Public bulletin dashboard shows CounterAgreement, OccupancyWires digest, RLA sample `n`, and names the detection types.

**Why:** Occupancy and RLA facts were on the index with no viewer except curl.

**How:** `infra/compose/grafana/provisioning/dashboards/json/zte-bulletin.json`; `pytest tests/harness/test_grafana_bulletin.py`.

**Hash:** `12bcc9f56981005f8507c06babb2ff6d6baf38cb`

## 2026-12-16 — Publish occupancy tamper

**What:** Rewritten occupancy with a stale digest publishes `ZTE.OccupancyTamper`.

**Why:** Tamper that only 409s is a private shout.

**How:** audit `RecordRLAComparison` / `OccupancyWires`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `4f379e13682f884e3b1b5b87cf344ce4077b68b0`

## 2026-12-16 — Publish biased RLA sample

**What:** A claimed sample order that does not match the seed publishes `ZTE.RLASampleBias`.

**Why:** Biased-RLA that only returns 409 is a private shout.

**How:** `DrawRLASample`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `c22adf3b3f6f7fa6edaa577a2ee8e08124f79857`

## 2026-12-16 — Audit OccupancyWires query

**What:** Audit `GET /queries/OccupancyWires` reads `OccupancyDriver` and returns the same digest counting published.

**Why:** Observers should not have to know counting's URL to fetch the RLA CVR bits.

**How:** audit `app.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `0e2c53405590fc6f2eebfc1bb7f4a7441384ddd8`

## 2026-12-16 — Publish mulligan decision

**What:** `TriggerMulligan` publishes `ZTE.Mulligan`. Software still does not void the contest.

**Why:** A government re-run that never leaves counting is rumor.

**How:** counting `app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `f452fbd0d59fd61f486106b5bd8677b00896ff16`

## 2026-12-16 — Publish virtual shuffle

**What:** `RecordVirtualShuffle` publishes `ZTE.VirtualShuffle` on the bulletin.

**Why:** Attested count order that stays in counting is a side channel the public cannot see.

**How:** counting `app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `6c995d181e9ac5c9fa8eba1b60389963737225fa`

## 2026-12-16 — Publish write-in disagreement

**What:** Split human write-in marks publish `ZTE.WriteInDisagreement` on the bulletin.

**Why:** Handwriting disagreement that never leaves counting is a private log.

**How:** counting `RecordWriteInMarks`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `ace0db5a028bf03b975269f5567babd8cfa21c63`

## 2026-12-16 — OccupancyWires as_of

**What:** `ZTE.OccupancyWires` carries `as_of` like other bulletin documents.

**Why:** A public occupancy copy without a clock cannot be compared to a later rewrite.

**How:** `occupancy_wires_doc`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `a6d68bbbc9efb048d30a6cc371e06ac21ddc9f7e`

## 2026-12-16 — Occupancy wires_sha256 tamper

**What:** `HttpOccupancyDriver` treats a `wires_sha256` that does not match the wires as `tampered`. RLA comparison is 409 `occupancy_tamper`.

**Why:** Publishing a digest is useless if the reader ignores a rewrite.

**How:** `occupancy.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `b668ec3cd3084b44e8e04d29a4ed2579d351ed5c`

## 2026-12-16 — CounterAgreement occupancy_sha256

**What:** Agreed `ZTE.CounterAgreement` carries `occupancy_sha256`, the same digest as `OccupancyWires.wires_sha256`.

**Why:** Agreement without a pointer to the occupancy copy lets a clerk swap the bulletin wires.

**How:** counting `app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `fe29c0a66135cbecb3d280d0a86cd562870d082e`

## 2026-12-16 — Occupancy wires_sha256

**What:** `ZTE.OccupancyWires` includes `wires_sha256`. Hash is canonical JSON of wires sorted by `ballot_id`. Query and bulletin emit the same field.

**Why:** A bulletin rewrite of occupancy bits must be visible without replaying every mark. Restacking the list is not a cheat.

**How:** `occupancy_wires_doc`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `7c8c404afc4efca087ac7d8651f50821101586ad`

## 2026-12-16 — Publish RLA paper and CVR detections

**What:** `RecordRLAComparison` publishes `ZTE.RLADiscrepancy` and `ZTE.RLAPaperDisagreement` on the bulletin. Paper split is no longer an HTTP-only shout.

**Why:** Detection that never leaves the audit process is a private log. Observers need the same facts.

**How:** audit `app.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `4a2a8e429fad4246106f5b37f7b9f494d4e274f6`

## 2026-12-16 — Publish occupancy on the bulletin

**What:** Counting publishes `ZTE.CounterAgreement` and `ZTE.OccupancyWires` when the triple matches. A split publishes `ZTE.CounterDisagreement` and no wires.

**Why:** The public copy of occupancy must not be a clerk file. OccupancyDriver still reads counting.

**How:** counting `app.py`; `BulletinBoardDriver` public types; `pytest tests/harness/test_counting_http.py`.

**Hash:** `b7045a4e589e2169e6cf8b8e0231a7f86fbe263d`

## 2026-12-16 — OccupancyDriver HTTP

**What:** `OccupancyDriver` port. Counting still writes `MemoryOccupancy`. Audit reads `HttpOccupancyDriver` `GET /queries/OccupancyWires`. `ZTE_COUNTING_URL` unset stays memory.

**Why:** Sharing an in-process map is a test trick. Live audit must not invent occupancy, and must not take a clerk body.

**How:** `services/counting/occupancy.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `5a178b2574573fab2a1a419550b0730603a1e38b`

## 2026-12-16 — RLA occupancy from CounterAgreement

**What:** Agreed occupancy lives in `MemoryOccupancy`. `GET /queries/OccupancyWires`. `RecordRLAComparison` looks up that wire. A clerk `cvr_wire` is 400. Disagreement or missing agreement is 409.

**Why:** Letting the comparison command carry the CVR lets a clerk invent the bits the paper is judged against.

**How:** `services/counting/occupancy.py`; counting and audit `app.py`; `pytest tests/harness/test_rla_sample.py tests/harness/test_counting_http.py`.

**Hash:** `2dde74c9e7af562baf7267318cdeca0c43badf4f`

## 2026-12-16 — RLA paper vs CVR comparison

**What:** `RecordRLAComparison` takes two human paper reads and the published occupancy wire. Match records. Paper split → `ZTE.RLAPaperDisagreement`. Paper≠CVR → `ZTE.RLADiscrepancy`. No auto-expand. No mulligan.

**Why:** Drawing a sample is not an audit. One reader can interpret to favor a side. Software must not hide a mismatch by expanding itself.

**How:** `rla.compare_paper`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `477c9eaa0835a8c2ee99fbc93a1c78c4b7ab3dda`

## 2026-12-16 — RLA sample on a public seed

**What:** Comparison RLA draw over committed sheet ids. `alpha` is a command knob. Seed and sample list publish. A claimed order that does not match the seed is 409 `biased_sample`. Expand continues the same permutation.

**Why:** A clerk-picked sample is the biased-RLA attack. The risk limit must not hide in a header.

**How:** `services/audit/rla.py`; `pytest tests/harness/test_rla_sample.py`.

**Hash:** `c685db54cc6131ac75ab927b842d1a443303a904`

## 2026-12-16 — Write-in human marks HTTP

**What:** `CropOccupiedWriteIns` from the camera PNG. `RecordWriteInMarks` needs two people on a pre-registered list or `not_on_list`. Split → 409 `ZTE.WriteInDisagreement`. No OCR.

**Why:** Occupancy bits are not a name. A majority of two invented readings would be a cheat. The helper was not on the CQRS wire.

**How:** counting `app.py`; `pytest tests/harness/test_writein_http.py`.

**Hash:** `af85fb0020eb1475b4b091ee0b66a9cf88699c59`

## 2026-12-16 — Virtual shuffle CQRS HTTP

**What:** `RecordVirtualShuffle` attests a per-counter Fisher–Yates order. Same seed retries. A different seed for the same counter is 409. Domain `zte-count:` so lab hopper seeds cannot collide.

**Why:** Scan order is a side channel. The module existed; counters still needed the public command.

**How:** `services/counting/app.py`; `pytest tests/harness/test_counting_http.py`.

**Hash:** `54b7014038138ab08aefbe253821c347596bc6a7`

## 2026-12-16 — Ledger ink, not brand

**What:** Fabric stays first `LedgerDriver`. Any crypto ledger could implement the port. Public-chain tally, zk-hidden election facts, and Hedera council/HBAR as 3-of-5 are refused.

**Why:** A follower pointed at Hashgraph/Hedera. The product is DLT. The ZTE fact is dual-control ink. Paper stays ground truth.

**How:** [CHOICES.md](architecture/CHOICES.md), [00-invariants.md](architecture/00-invariants.md), [05-drivers.md](architecture/05-drivers.md).

**Hash:** `169bb41c62b0428de7840ce6133d89001e8b614e`

## 2026-12-16 — Observer report intake

**What:** `SubmitObserverReport` on the audit service. Dual-party captains file separately. Bulletin `ZTE.ObserverReportIndex` is counts. Full text stays permissioned. Not a veto. Not a mulligan.

**Why:** OpenAPI already named the command. Captains need an honest path that does not hide the filing and does not let one story void a contest.

**How:** `services/audit/app.py`; `pytest tests/harness/test_observer_report.py`.

**Hash:** `ea0f1380260a2892b76fa76b6ef973982aa61f07`

## 2026-12-16 — Publish canonical images

**What:** `PublishImages` writes `ZTE.PublishedImageSet` to the bulletin. Public fetch is cleaned PNG only. Camera originals stay on lab `/objects`. `RecordImageSubstitution` is idempotent.

**Why:** Commitments without a public canonical set leave counters nothing honest to read. Publishing the camera PNG would leak handwriting and stray ink.

**How:** `services/capture/publish.py`; BulletinBoardDriver type `ZTE.PublishedImageSet`; `pytest tests/harness/test_publish_images.py`.

**Hash:** `29bee4ff070d256d742218a7de6abaeba3c29482`

## 2026-12-16 — Counting CQRS HTTP

**What:** FastAPI counting service. `RecordCounterReport` until three counters. Match → `CounterAgreement`. Mismatch → 409 `ZTE.CounterDisagreement`. `TriggerMulligan` records a government decision. No XML. No silent average.

**Why:** Registration and capture already speak CQRS. Counting logic in modules was not on the public wire.

**How:** `services/counting/app.py`; ObservabilityDriver Null; `pytest tests/harness/test_counting_http.py`.

**Hash:** `e63c6804a6b5f05a685d6bcb820e37decf297d9c`

## 2026-12-16 — Write-in crops for parallel humans

**What:** Occupied write-in oval → `WriteInBox` crop. Empty oval → no crop. Humans pick a pre-registered id or `not_on_list`. Split marks → `ZTE.WriteInDisagreement`. No OCR.

**Why:** Names are not on the public wire ballot. A majority of two invented readings would be a cheat.

**How:** `services/counting/writein.py`; `pytest tests/harness/test_writein_humans.py`.

**Hash:** `833a2cf063eaebc852f271e83377e2865318d8b7`

## 2026-12-16 — Virtual shuffle before each counter

**What:** Fisher–Yates on committed sheet ids with `SHA-256(zte-count:{seed}:{i})`. One public seed per C++/Go/Rust stack. `ZTE.VirtualShuffle` records order. NIST hashes still agree.

**Why:** Time-of-day scan order must not be an input. Lab hopper seeds must not collide. Hands still shuffle paper.

**How:** `services/counting/virtual_shuffle.py`; `pytest tests/harness/test_virtual_shuffle.py`.

**Hash:** `70dfe7a075c64f8c46e8288ff6bb2a4a27071c10`

## 2026-12-16 — Vote-for-1 inside each counter

**What:** C++ / Go / Rust apply most-filled when geometry has `vote_for`. Tie epsilon is half the fill threshold. Equal full ovals stay overvote bits. A dotted stray oval loses to a full oval. Occupancy suite omits `vote_for`.

**Why:** A 12% slash must not overvote a 90% bubble. The knob cannot live only in Python `wire_read`.

**How:** Independent contest rules in each binary. `pytest tests/harness/test_vote_for_one.py`.

**Hash:** `bc977c820f506a9d4ea8492dcf111ec7dd619fbf`

## 2026-12-16 — Occupancy NIST CVR/ERR hashes

**What:** Map occupancy bits to `CVR.CastVoteRecordReport` and ERR-shaped `ElectionResults.ElectionReport`. SHA-256 of canonical JSON into `ZTE.CounterReport`. Frozen `GeneratedDate`. Sheet `U`, not voter ids. Hash disagreement is DETECTED.

**Why:** CounterDriver promised NIST output. Averaging hashes would hide a cheating stack.

**How:** `services/counting/nist_out.py`; `pytest tests/harness/test_nist_cvr.py`. Vote-for-1 argmax waits.

**Hash:** `a79dc90a663eb264bce2035a520c777f81708350`

## 2026-12-16 — Count-triple occupancy DETECTED

**What:** Agreement handler on occupancy bits. Matching C++/Go/Rust reports → `agreed`. One flipped box → `ZTE.CounterDisagreement`. Live mayor suite must match.

**Why:** Count-triple DETECTED was still owed. A silent average is a cheat.

**How:** `services/counting/agree.py`; `pytest tests/harness/test_count_triple.py`. CVR/ERR hashes wait.

**Hash:** `e5fd270bf3821d37d6a2f2ba046672e8c36b8574`

## 2026-12-16 — Rust occupancy counter

**What:** Independent Rust classifier on the mayor `fixture_suite` PNGs. Median darkness inside an oval shrunk 7 px versus the public fill threshold. Occupancy bits including overvotes.

**Why:** C++ and Go still leave a missing third stack. Classification must not be copied from either of them or from `wire_read`.

**How:** `services/counters/rust/`; `cargo build --release`; `pytest tests/harness/test_rust_counter.py`. Vote-for-1 argmax and CVR/ERR wait.

**Hash:** `d20349fc17d52249091f870fe6d2764bdf3c3a2b`

## 2026-12-16 — Go occupancy counter

**What:** Independent Go classifier on the mayor `fixture_suite` PNGs. Mean darkness inside a 0.6-radius ellipse versus the public fill threshold. Occupancy bits including overvotes.

**Why:** C++ alone is still one vendor. Classification must not be copied from `wire_read` or the C++ inner-half count.

**How:** `services/counters/go/`; stdlib `image/png`; `pytest tests/harness/test_go_counter.py`. Rust and CVR/ERR wait.

**Hash:** `29d487e0c0c10365f472f46fde91a1202b3c9480`

## 2026-12-16 — First C++ occupancy counter

**What:** Independent C++ classifier on the mayor `fixture_suite` PNGs. Inner-half oval, luma < 128, public fill threshold. Occupancy bits including overvotes. No handwriting. No shared mark library.

**Why:** Triple count starts with a binary that is not `wire_read.py`. One vendor stack is not a count.

**How:** `services/counters/cpp/`; `./services/counters/cpp/build.sh`; `pytest tests/harness/test_cpp_counter.py`. CVR/ERR, vote-for-1 argmax, Go/Rust wait.

**Hash:** `47b8ad4af9b4184a102b822de51ca1bd3c85f5a7`

## 2026-12-16 — Laptop Jepsen suite on LedgerDriver

**What:** Concurrent soft-delete keeps every attribution. Crash reopen. Idempotent retry. Order is append sequence, not `issued_at` / UUIDv7. Partition nemesis is explicit failure.

**Why:** Extra Fabric/DuckDB folders are not a cluster. The port can fail on one laptop.

**How:** `DuckLedgerDriver`; `pytest tests/harness/test_jepsen_ledger.py`. No hard-delete method.

**Hash:** `13cb215a4d2717a71aefb8076a63525d8055678e`

## 2026-12-16 — Spoil, void, walk-away as close facts

**What:** `RecordCheckIn` / `RecordBallotIssued` / `RecordWalkaway` / `RecordSheetVoid` / `RecordProvisionalHeld`. Query `PrecinctClose`. Government labels the sheet. No auto-void of the race.

**Why:** People vs VOID math was dataclasses. The envelope is a fact when they say so.

**How:** `precinct_close` in `close.py`; capture CQRS; `pytest tests/harness/test_precinct_close.py`.

**Hash:** `90ef2ba3bb8cd8ef61adc8e958584e490c213404`

## 2026-12-16 — Capture DETECTED fixtures vs people identity

**What:** Extra sheet after check-in is `DuplicateSheetEvent`, not another person. Mark flip is disagreement, no commit. 1000 vs 1005 fails `PeopleClose`.

**Why:** Catalog rows for stuffing and selective under-count needed a harness signal, not only poison-pack HTTP.

**How:** [test_capture_attacks.py](../tests/harness/test_capture_attacks.py); `PeopleClose` / `SheetClose`. IRL shirt / sole-office stay out.

**Hash:** `b1df9ed2e430fbfe7cd3037a2d5e03a73bbb942a`

## 2026-12-16 — ObservabilityDriver Null sink; native Grafana

**What:** `ObservabilityDriver` with default Null (nowhere). Memory fake for tests. CQRS HTTP counts/spans through the port. Native Grafana twin of Compose.

**Why:** Grafana/OTLP must not be imported by handlers. Docker is not required to look at a dashboard. OpenTelemetry Protocol (OTLP), not OLTP.

**How:** `services/observability/`; `infra/grafana/native/up.sh`; inject `MemoryObservabilityDriver`.

**Hash:** `73959845d544d455b920e17b51d91730a6d61307`

## 2026-12-16 — Capture notes image commitment for canaries

**What:** Successful `CommitImagePair` / `PairScanPasses` posts `NoteImageCommitment` for that `U`. Reveal stays 409 until the pair exists. Mismatch does not note.

**Why:** Canary page-id after image commit was a lab stub. Gist #17 already required the live hop.

**How:** `commitment_note.py`; `ZTE_REG`; inject `note_commitment` in tests. Down registration does not unwind the cameras.

**Hash:** `4ed1a4b221ea4613eebcbc7feb3083901f767a80`

## 2026-12-16 — Rules gist #17: operational close and hardware

**What:** Public gist DESIGN BASELINE **#17**. 1 person = 1 successful vote; EAC sheet buckets; 6–12 bin collator; dual-scan may be one camera, two passes.

**Why:** The portable red-team baseline still had door ≈ processed sheets and an abstract shuffler. Field accounting and catalog hardware are the rules.

**How:** [election-infrastructure gist](sources/election-infrastructure-gist.md); snapshot [raw](sources/election-infrastructure-gist-raw.md). Page https://gist.github.com/twinforces/d99236e3da06118ee14506f6979997e5

**Hash:** `c0db5a9470dc76f8249c2facfe5a1e26cbdceaff`

## 2026-12-16 — One person, one successful vote

**What:** People identity `checked_in = successful_votes + logged_nonvotes`. Sheet inventory stays EAC. Jepsen first slice is a laptop nemesis, not extra folders.

**Why:** VOID/spoil/walk-away/provisional must not count as a second vote. Two DuckDB or Fabric trees on one kernel are not a partition.

**How:** `PeopleClose` / `SheetClose` in `services/capture/close.py`; [29](architecture/29-ballot-reconciliation.md); [13](architecture/13-jepsen-ledger.md).

**Hash:** `e5e10aca99d2033435393607eceaa03241458b36`

## 2026-12-16 — Variable-count riffle on 6–12 bin collators

**What:** Use every tray on a 6–12 bin machine. Draw \(k\) uniformly from \(2..n\), then \(k\) random riffles into \(n\) bins. Final order is printed `U`s.

**Why:** Fixed 2–3 bin / 6-pass ignored the hardware Pierce can actually buy. Random \(k\) also hides pass count.

**How:** [26](architecture/26-shufflers.md) table from IRL simulation; `python3 scripts/collator_shuffle.py --bins 10`.

**Hash:** `5ff3640fe4ea44014b23a6cd7645ad261e615b6d`

## 2026-12-16 — 2–3 bin random riffle (replaces prime-step)

**What:** Physical hopper is a 2- or 3-bin random riffle, default 6 passes. Final order is printed `U`s. Prime-step / large-prime collator recipe withdrawn.

**Why:** Commercial collators are 6–12 bins. Round-robin into 37 piles is not hardware that exists.

**How:** [26](architecture/26-shufflers.md); `collator_shuffle.py`; `python3 scripts/collator_shuffle.py --bins 2 --passes 6`.

**Hash:** `f5cd425f1469b2a1ed9b7ba701e51f3947b288d5`

## 2026-12-16 — Collator prime-step physical shuffle

**What:** Physical hopper recipe: commercial multi-bin collator (or hand piles), random prime \(p\), reverse restack, human cut. Default 5 passes. Simulator prints an operator log.

**Why:** Hands-only riffle does not scale to ~100 sheets. Software still does not spin the precinct hopper. Mixing quality checked by rising sequences.

**How:** [26](architecture/26-shufflers.md); `collator_shuffle.py`; `python3 scripts/collator_shuffle.py`.

**Hash:** `4d3b5252666fa44a3eb89834b85412c6e0813d15`

## 2026-12-16 — Canary claim stores bind hash

**What:** `LoadCanaryEnvelope`, `RecordCanaryClaim`, `RevealCanary`. Claim persists `SHA-256(C || U)`, not `U` or `C`. Reveal after `NoteImageCommitment`. Envelope remaining is public.

**Why:** `C` is single-use. The office must not get a shopping list of canary `U`s. Early reveal is an event, no page.

**How:** `canary.py`; registration DuckDB tables; queries `CanaryEnvelopeStatus` / `CanaryPage`.

**Hash:** `a4ac32d0c81d0a265cb471bad85648689806bf60`

## 2026-12-16 — OpenSearch bulletin + Grafana compose

**What:** Compose actually boots OpenSearch, Grafana, Redis, Tempo. Registration publishes name-frequency reports through `BulletinBoardDriver`. Grafana dashboard reads `zte-bulletin`.

**Why:** The public copy of counts was DuckDB queries only. Named Compose images did not listen or provision.

**How:** `OpenSearchBulletinBoard` / `MemoryBulletinBoard`; `ZTE_OPENSEARCH_URL`; `infra/compose/grafana`. Graylog is profile `logs`.

**Hash:** `e3d6a78ca36371af5a6fd06a24d4200125a61ed6`

## 2026-12-16 — Kitchen platen eSCL dual-scan set

**What:** Follow the Epson box: DELETE leftover jobs, retry NextDocument 503, prefer platen, JPEG→PNG. QR decode upsamples 2×/3×. Ingested kitchen PNGs plus ten-ballot issue/poison receipts.

**Why:** The device is not the ICD. Dual-scan on one glass is two passes paired by `U`. Shared object store so ScanNext SHA is fetchable.

**How:** `escl.py`, `qr_read.py`, `test_capture_escl.py`, `tests/harness/kitchen/`, `scripts/ten_ballot.py`. ImagingDriver note.

**Hash:** `4255cb547dfa083bd2ef335cb18e47eac75d065d`

## 2026-12-16 — Rules gist #16: canary slip QR and bind hash

**What:** Public gist `Elections.md` DESIGN BASELINE **#16**. Canary id is always two-part. Slip is one QR (`C`). Claim stores `SHA-256(C || U)`. Reveal after commit.

**Why:** Architecture already locked this. The portable red-team baseline still said optional `E`+`U` default off.

**How:** [election-infrastructure gist](sources/election-infrastructure-gist.md); snapshot [raw](sources/election-infrastructure-gist-raw.md). Page https://gist.github.com/twinforces/d99236e3da06118ee14506f6979997e5

**Hash:** `a5a5ba8fbcdd816e47b8b21ffca025b9fc69f62f`

## 2026-12-16 — Canary slip is one QR; claim stores bind hash

**What:** Envelope slip is coupon `C` as a single QR. Precinct claim stores `SHA-256(C || U)`, not `U`. Reveal after image commit submits `C` and `U`.

**Why:** `C` must not unlock a different sheet. The office must not get a shopping list of canary `U`s. Walk-up still tells the room who asked.

**How:** [23](architecture/23-canary-oracle.md), [22](architecture/22-identity.md); `C` is `E`. Ballot QR unchanged. Scanners stay blind.

**Hash:** `8da4f8a4d2b2587018b736d559d7a129bf39b980`

## 2026-12-16 — Oval-stroke register; stray ignores platen residual

**What:** Style correlation matches oval strokes (and rules), not a whole-page patch. Stray extra is dark scan minus dilated style ink.

**Why:** Filled bubbles and a 480×360 of names are a bad warp target. Kitchen “strays” of 70k px were ghost glyphs from A4 platen skew, not Hello / the smiley.

**How:** `style_correlation_mask` is outline-only. `extra_ink_pixels` dilates style 3 px and the allowed oval 2 px.

**Hash:** `319ad406594735c0f77a754778996e47b37be3df`

## 2026-12-15 — Style-page correlation

**What:** After fiducials, register the scan to `cached_style_page` using known text, then ECC.

**Why:** Two corners can be clipped or biased. The style we painted is already a dense target. Overlay, oval interiors, write-in crops, and corners are masked.

**How:** `orient._register_style`; `canonicalize_png(png, book)` from wire/QR/stray. Match a text patch, refine with OpenCV ECC. Skip a wild warp. Test: wipe fiducials, shift, still read Dan.

**Hash:** `f5ee8fff8d2fd7db7a82a648d90b4085151deeb7`

## 2026-12-15 — Style ink is a registration field

**What:** Architecture lock: the cached style raster (names, headers, oval strokes, emoji, rules, fiducials) is known paint and may be used to register a scan.

**Why:** We already split style from overlay. Extra dedicated marks are optional; the face we typeset is already a dense target. Mask what changes per sheet: `overlay_rects`, oval interiors, write-in crops.

**How:** Notes in 07, 08, CHOICES, 14. Live canonicalize is still two-point fiducials; style correlation is the next warp, not a reprint.

**Hash:** `2819b2fdbde63891f1596b525309898fad8713ee`

## 2026-12-15 — Fine affine from two fiducials

**What:** After 0/180, pin the UL square and LR circle onto published letter centers with a two-point similarity (scale, rotate, translate).

**Why:** Kitchen pass B put ink in the printed ovals while layout boxes sat left and low. `to_letter` pad does not register marks. A thin X in No is a fill question only after the oval is on the ink.

**How:** Corner blobs by size/compactness (QR is not a mark); wider corner pad; two-point Helmert → PIL inverse AFFINE; skip if blobs are weak or scale is wild. Extra printed marks are allowed on a later style. Tests: shift, 4° skew, residual ≤ 2 px, kitchen write-in sheet if ingested.

**Hash:** `7f17ad8f4330a5dcac9b00184963090c9c5831be`

## 2026-12-15 — Ballot header: U below title, emoji glyphs

**What:** Sheet `U` sits under the measured title line. Option sequences paint with a color-emoji face, then flatten to gray for print.

**Why:** Live paper had the UUID running through “Ballot” and empty boxes where fox/skull should be. Arial has no emoji glyphs.

**How:** `layout.py` header y from font bbox; Apple Color Emoji (Noto fallback) with `embedded_color`; style page RGB then `L`.

**Hash:** `f0dd7aed52829b925a20476561a48b12f61024ee`

## 2026-12-15 — Kitchen scans land in the capture test set

**What:** `ten_ballot.py ingest` writes platen PNGs and a manifest to `tests/harness/kitchen/`. Twelve sheets × two passes. Distinct from occupancy fixtures.

**Why:** The kitchen pile is the capture regression corpus. Synthetic filled bubbles do not replace Epson bytes.

**How:** `tests/harness/kitchen_set.py`; replay test skips while `count` is 0.

**Hash:** `23658ca1fe01e681bba937d645c6f05b76f4acb9`

## 2026-12-15 — Canonical substitution on dual-scan commit

**What:** `CommitImagePair` writes `scrub_from_wire` as a new PNG and `ZTE.ImageSubstitution`. Stray-mark sheets keep the camera original; public occupancy has no margin ink.

**Why:** ORIGIN asked for stray detection plus canonical replacement. Detection alone was not the bulletin-board image.

**How:** `layout.scrub_from_wire` from `try_commit_pair`; `ImageSet.substitutions`.

**Hash:** `78c5ded1c44163ed84cb97ff903a72d777165ed7`

## 2026-12-15 — Ballot reconciliation vs vendor close tapes

**What:** Architecture note 29 records EAC/Democracy Fund/Brennan/Hart/ES&S inventory identity and maps it onto door ≈ paper ≈ committed unique `U`.

**Why:** “Ballot reconciliation” in the field often means DS200 public count vs poll book. ZTE must keep unused/spoiled/provisional buckets and refuse scanner contest totals.

**How:** [29-ballot-reconciliation.md](architecture/29-ballot-reconciliation.md); REFERENCES.

**Hash:** `78c5ded1c44163ed84cb97ff903a72d777165ed7`

## 2026-12-15 — Poison pack: duplicate U and bad QR signature

**What:** `PrintPoisonBatch` AirPrints a cloned issued `U` and a sheet signed with the wrong key. Capture emits `ZTE.DuplicateSheetEvent` and `ZTE.BadSheetSignature`. Boxes still commit. Not issued inventory.

**Why:** The kitchen test should mix stuffed IDs and forged QRs without assembling each defect as its own atom.

**How:** `services/ballot-production/poison.py`; `qr_auth.py`; `ten_ballot.py poison`.

**Hash:** `790999400d4025c9ca3903208e6a7f5c49730bb0`

## 2026-12-15 — Stray ink is an event, not a crop

**What:** Extra ink outside selection regions records `ZTE.StrayMarkEvent`. Boxes still commit. Sub-millimeter dust is ignored.

**Why:** The kitchen pile will have a margin scribble. Software must shout, not erase the original PNG.

**How:** `stray.detect_stray` vs empty style with ovals/write-in/QR masked; `STRAY_MIN_PIXELS` 144.

**Hash:** `a5e03f85cfa107dea1b05e407e56067d6cb5935d`

## 2026-12-15 — X and light blob count as marks

**What:** Wire read treats a cross or a small ink blob in the oval as `mark` at 10% fill.

**Why:** Kitchen-table ballots are sharpie, not machine-filled ellipses.

**How:** `test_hand_marks.py`.

**Hash:** `a491b2b7c94321b9c5fb0b8e7b813735a9d50490`

## 2026-12-15 — Ten-ballot print batch and pair-by-U

**What:** `PrintIssuedBatch` issues and AirPrints N sheets. `PairScanPasses` matches two capture lists by QR `U`. Kitchen protocol is in TEN_BALLOT.md.

**Why:** The home test shuffles between passes. Hopper order is not identity.

**How:** Registration batch command; capture `PairScanPasses`; `scripts/ten_ballot.py`.

**Hash:** `9146a361fded456a93010bb5f6c0c18c2a6e9669`

## 2026-12-15 — Fiducials rotate wrong-way scans

**What:** Square UL / circle LR decide 0/90/180/270. QR and oval reads run after canonicalize.

**Why:** Pierce’s kitchen test puts the same ten sheets through the glass twice, second time the wrong way.

**How:** `orient.py` compactness of corner blobs; landscape pages rotate to portrait first.

**Hash:** `f269204987b71b7fce45ad03bb8740a1ed8928c4`

## 2026-12-15 — QR off the glass names U

**What:** Capture decodes the sheet QR. Dual-scan mismatches if the two cameras read different Us. Clerk `printed_code` is not the identity.

**Why:** The paper is the name. A typed field is not.

**How:** `qr_read.py` + OpenCV; unsigned `{U}/p{page}` and signed `{U}/p{page}.{sig}`.

**Hash:** `84fff9c8bed4a84ba56159c888dcb1dd66fc6d1e`

## 2026-12-15 — Dual-scan agrees on vote boxes

**What:** `CommitImagePair` reads each PNG to a `ZTE.WireBallot` and commits only when the bits match. Margin dust is ignored. A mark flip is `ZTE.ScanDisagreement`.

**Why:** Live dual-scan is boxes, not pixel identity.

**How:** `wire_read.py` fill vs empty style oval; 10% threshold; vote-for-1 argmax; tie epsilon half threshold.

**Hash:** `ea47c46f57ef04e1551fba5fd810aea5fd7d070e`

## 2026-12-15 — AirPrint, AirScan, lab hopper

**What:** IPP/AirPrint print of issued letter PDFs. eSCL pull-scan to PNG. Lab hopper shuffles PNG pages before `ScanNext`.

**Why:** Generate was not print. Capture needed a camera port without tallies. Hands still shuffle live paper.

**How:** `print_ipp.py`, `paint_book_pdf`, capture `escl.py` / `hopper.py`. Device XML stays on the box.

**Hash:** `4e9c379a1597d24c36cb5e6b00482a0955d4b19f`

## 2026-12-15 — Rebuild DuckDB from Fabric facts

**What:** Empty DuckDB working tables are projected from a Fabric JSON export at boot. Published definitions and issued sheets carry YAML/book and payloads on the fact so they can rebuild.

**Why:** Losing the cache file must not lose the roll. Fabric is the ink. DuckDB `read_json` is the fast ingest.

**How:** `export_facts` → temp JSON array → `read_json` → SQL project in `materialize.py`.

**Hash:** `ce49b1ce4a37e94d88f81a5b1d43e0b26b4c312e`

## 2026-12-15 — Registration writes Fabric facts

**What:** Uvicorn `append_fact` hits the native Fabric gateway first; DuckDB is the working set. Pytest still uses the DuckDB fake. Chaincode `ListFacts`; pending proposals carry body; endorsements are facts.

**Why:** DuckDB is a cache of ledger ink, not a second Fabric. Paper, 3-of-5, and PIV stay the public offer.

**How:** `runtime_app()`; `Ledger.attach_fabric`; `ZTE_LEDGER=fabric` default for uvicorn.

**Hash:** `f08254ee8dc875d9756f51dfab309604f8ba65ed`

## 2026-12-15 — Native Fabric lab (Crypto Fairy)

**What:** Laptop Fabric 2.5.16 as native `peer`/`orderer` plus CCAAS and the existing JSON gateway. Docker is not required. MSP/TLS is the Crypto Fairy: enrolled who/what/where.

**Why:** [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me) calls behind-the-scenes crypto **The Crypto Fairy**. Magic fairy dust is that metaphor, not a claim that Fabric replaces paper. Jobs, paper, and sunlight stay the offer. A Mac does not need Docker Desktop to exercise the adapter.

**How:** `infra/fabric/native/`; CHOICES row; chaincode refuses hard-delete names.

**Hash:** `9650c5b72ecdb9bb64cd09982da463db41055598`

## 2026-12-15 — Demo gallery on GitHub Pages

**What:** Publish the screenshot gallery (and extensions schema) to [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/).

**Why:** Browse the web-only demo without cloning. Schema `$id` already lived under that host.

**How:** `.github/workflows/pages.yml`; Actions Pages source.

**Hash:** `ca48a60f5417210ed2aa3d872b9ea7fa253e518a`

## 2026-12-15 — Screenshot demo gallery

**What:** Static gallery of the web demo: public board, ACK, official console, issued sheet, OpenAPI. Seed script fills a live ledger for recapture.

**Why:** Show every current surface without claiming a hosted election. Paper generation is already the hand-count milestone.

**How:** [docs/demo/](demo/); `scripts/seed_demo.py`. Public board clears a stale fetch error on success.

**Hash:** `fb296dc20545e620173f86c054d8c9d5990e61c5`

## 2026-12-15 — Hand count is the milestone at paper generation

**What:** Once official ballots can be generated, a jurisdiction can canvass by hand. Scan and triple software counters are not required for that path.

**Why:** Paper is already ground truth. Do not wait on cameras to have an election.

**How:** CHOICES row; [09-counting.md](architecture/09-counting.md).

**Hash:** `f6e23a5bbfceabfc791f04bebd8c46f0ee4e478c`

## 2026-12-15 — Issued QR is a signature over random U

**What:** `IssueBallotSheet` mints UUIDv4 and puts `{U}/p{page}.{sig}` in the QR. Verifiers use `BallotIssuePublicKey`. UUIDv7 remains the ledger issue-fact id, not the paper id.

**Why:** A photographable UUIDv7 leaks mint time even when signed. A signature over random U proves the jurisdiction issue key, not a voter.

**How:** `sheet_sign.py` Ed25519 PLACEHOLDER (not FIPS 201). `/official` Issue signed U.

**Hash:** `70103979ea868715d57e77e9d275724761a47832`

## 2026-12-15 — Scrub marked ballots from the cached style

**What:** `scrub_from_wire` paints the public PNG from the published style page, overlays `U`, fills ovals from the agreed `ZTE.WireBallot`. Records `ZTE.ImageSubstitution` with style-page hashes. Fixture suite uses that path. Camera PNG is not cropped.

**Why:** Print and public replace share one raster. Handwriting and stray ink stay off the bulletin board; the original stays for auditors.

**How:** `layout.scrub_from_wire`; occupancy only on write-in ovals.

**Hash:** `29e4a8640c3c3be4478336d372c8cc738e16d9cc`

## 2026-12-15 — Ballot sheet U is random, not UUIDv7

**What:** Minted printed codes are RFC 9562 version 4. UUID-shaped UUIDv7 is `timestamped_u`. `ZTE.WireBallot.id` is v4. Ledger facts stay v7. `/official` Random U.

**Why:** UUIDv7 carries a Unix timestamp. Paper and QR must not say when the sheet was minted.

**How:** `uuidv4`; `NextPrintedCode`; `printed_u_error` in `layout.py`.

**Hash:** `ba238b93bf0bd831e034606cda5be466a5d997e5`

## 2026-12-15 — Publish ballot definition; cache style then overlay U

**What:** Style rasters (fiducials, contests, empty ovals) are generated once and cached. Print overlays QR `{U}/p{page}` and the U note. Gov clerk `PublishBallotDefinition` freezes a template `ZTE.BallotBook` (barcode is `style_id/p{page}`, not a souvenir U). Query `PublishedBallotDefinition`. YAML forest export wrap 100.

**Why:** Printing many sheets of one style should not rerun typesetting. Official geometry is a snapshot printers and counters can share.

**How:** `layout.py` cache + overlay; `yaml_flow.dump_forest`; `/official` Publish definition.

**Hash:** `aa9309ccb745822a576c771dafd4bc7f013ab8e2`

## 2026-12-15 — Public-domain lines for test initiatives

**What:** Arbitrary test ballots mix clone-name candidates with initiative/proposition titles from Shakespeare and out-of-copyright poems. Blank measures get a line. `/official` Poem line button.

**Why:** Candidate clones were not enough. Measures need readable dummy questions that are not copyrighted statute.

**How:** `arbitrary_test_ballot`; `measure_lines.py`; `NextMeasureLine`.

**Hash:** `fa622c5533c7b9427f45d25cfab414c277fdce5e`

## 2026-12-15 — Comic-book clone names

**What:** Unnamed options and wire-ballot fixtures pick a name from Elasticsearch 2.x `names.txt` (superheroes and villains). `/official` Clone name button. Query `NextCloneName`.

**Why:** Distinctive labels for clones, the way unnamed Elasticsearch nodes used to work. Not legal candidate names.

**How:** Vendored `third_party/elasticsearch-names/names.txt`; `clone_names.next_clone_name`.

**Hash:** `19ca9f109f1584f5dbb3d6ab1dcd38bc632e8619`

## 2026-12-15 — Wire-ballot occupancy fixture suite

**What:** Enumerate mark/no-mark per contest, paint filled-bubble PNGs, hash the bytes. Overvotes are expected-fail. Write-in ovals are occupancy only.

**Why:** The later C++/Go/Rust counters need a public suite. Naive `2^n` of a whole style explodes.

**How:** `fixture_suite` in `wire_fixtures.py`; shard cap eight ovals; larger contests empty/singles/pairs/all.

**Hash:** `3e000d30da4f9294c6c2c75707171db30c393472`

## 2026-12-15 — Layout hints per precinct style

**What:** `AssignStyleContest` puts a catalog race on a precinct. Local measures need not appear everywhere. Hint overrides live on that assignment.

**Why:** A city levy changes pagination. One county-wide page-break list cannot typeset every ballot.

**How:** `style_contests`; preview and PNG take `precinct_id`; `/official` Put on precinct.

**Hash:** `89d87e09ddc1d1e28c1d9236aaae491b2892afbe`

## 2026-12-15 — Write-ins and layout hints

**What:** Optional write-in oval plus handwriting crop. Clerk hints: start on a new sheet, keep contest together, group header, divider after.

**Why:** Occupancy is machine-readable. Names are humans at count, not optical character recognition. Pagination still packs paper; humans supply page breaks and grouping.

**How:** Contest fields `write_in`, `break_before`, `keep_together`, `group`, `divider_after`; `ZTE.WriteInBox`; `/official` checkboxes. Counting UI deferred.

**Hash:** `fb6d1c84f57074c3e3dd03578347ec699bf798c5`

## 2026-12-15 — Always paginate the ballot face

**What:** Layout packs as many races as fit on a letter sheet, then emits the next face. `ZTE.BallotBook`. Clerk PNG stacks pages. QR is `U/p{page}`.

**Why:** Ballots save paper. Pagination is the layout, not an overflow exception.

**How:** `_pack_pages` in `layout.py`; `paint_book_png`; `/preview/ballot.png`.

**Hash:** `7626a8b682686f452b9bdcfee2d8c729cd885bf9`

## 2026-12-15 — Election definition is a gov clerk task

**What:** `DefineContest` / `DefineOption` / soft-delete apply immediately for the government seat. Other seats get `gov_required`. Roll mutations stay 3-of-5.

**Why:** Typesetting the ballot is boring office work. The toxic case is who may vote.

**How:** `_gov_clerk` in registration; `/official` Add contest / Add option.

**Hash:** `bed747456620df6c1c9cc2560574d647f66920a3`

## 2026-12-15 — Ballot face in contest admin

**What:** `/official` Ballot definition shows the 300 dpi face next to contests. `GET /preview/ballot.png` rasters the current definition.

**Why:** Contest admin and layout are one loop: endorse an option, see the oval.

**How:** `paint_png` on the live contest list; Vite proxies `/preview`. GET queries and the PNG send `Cache-Control: no-store` so a cached empty pending list cannot hide a new 3-of-5 row.

**Hash:** `ef6e56ccdaf3a89df8ce7f94c92bf0fbd361f711`

## 2026-12-15 — Contest / candidate / measure admin

**What:** 3-of-5 admin for `DefineContest` and `DefineOption` (candidate office, initiative, proposition). Soft-delete. `/official` lists contests and previews layout. Not VRI.

**Why:** The roll does not own the ballot face. Toxic office still cannot write contests with one key.

**How:** DuckDB `contests` / `contest_options`; `ListContests`; `BallotFacePreview`.

**Hash:** `f1ce275198bcd17f5669f2ff7b51ce1039cf09f5`

## 2026-12-15 — List-to-grid layout + 300 dpi PNG

**What:** `layout_ballot` places fiducials, QR of `U`, names, emoji, ovals. `paint_png` rasters letter at 300 dpi. Registration still has no candidates.

**Why:** Geometry must exist before capture. Voters and candidates are different ledgers.

**How:** `services/ballot-production/layout.py`; Pillow + segno.

**Hash:** `54a3d1aa47eeafe88a5ebe5c10282371eaf059f2`

## 2026-12-15 — Ballot face is list → grid

**What:** Layout is a function of the contest list. Standard grid; paint from Ballot Definition coordinates. Tweaks republish boxes. Chromium/HTML is preview only, not the geometry engine.

**Why:** Flexibility and a nice-looking ballot without a second layout that the scanner cannot see.

**How:** [07-ballot-production.md](architecture/07-ballot-production.md).

**Hash:** `7dd6f3d61b8bacff64e22e119abffa30e3d39f59`

## 2026-12-15 — Sloppy one-emoji-per-Unicode-group

**What:** Allow-list construction is at most one fully-qualified glyph per Unicode emoji group. Designer rejects two smiles, off-list sequences, collisions. Example list is not the law.

**Why:** Categories (smiles, animals, people, …) are a cheap distinctiveness proxy without inventing a blessed catalog.

**How:** vendored `emoji-test.txt` 16.0; `emoji_designer.py`; `test_emoji_designer.py`.

**Hash:** `25d7345a437ddd89cf7796b68f8f69906a2f8b5b`

## 2026-12-15 — Punt designer emoji tests

**What:** No ZTE default emoji allow-list. Designer-reject tests wait. Unicode/Noto are not a ballot catalog.

**Why:** The blessed set is a jurisdiction 3-of-5 publication. Scraping emoji charts would silently pick glyphs.

**How:** [28-emoji-sequences.md](architecture/28-emoji-sequences.md); [14-open-questions.md](architecture/14-open-questions.md).

**Hash:** `db45f19339118c0d19725bd93341dfdbf4802a54`

## 2026-12-15 — Demo is web-only

**What:** Working demo stays React+Tailwind (`/` ACK, `/official`). Native Swift/Kotlin remain the phone product lock; they are not this demo.

**Why:** One surface to show the roll, 3-of-5, ACK, and passkey PLACEHOLDER. Do not start iOS/Android stubs yet.

**How:** [11-clients-mvvm.md](architecture/11-clients-mvvm.md); [clients/mobile/README.md](../clients/mobile/README.md).

**Hash:** `dac982c32a25f606098d4b4b288fb6f81510f0a0`

## 2026-12-15 — Passkey placeholder stub

**What:** Implement WebAuthn passkey PLACEHOLDER: bind `credential_id` to an enrolled seat. Signatures are not verified. JSON and `/official` repeat disclaimers. Not voter login. Not PIV.

**Why:** Demo ceremony for phone/platform keys without pretending they replace FIPS 201 writers.

**How:** `passkey_placeholder.py`; commands `BeginPasskeyChallenge`, `FinishPasskeyRegister`, `FinishPasskeyUnlock`; disclaimer banner in `Official.jsx`.

**Hash:** `ab490ff008712e1455cea20c96f02cd28fc84ebb`

## 2026-12-15 — Platform passkeys placeholder

**What:** Document how sites access phone/platform keys (WebAuthn passkeys). Not implemented. Not voter login. Not a PIV replacement.

**Why:** `/official` will need a real authenticator; the industry push is passkeys, which are a different threat model than FIPS tokens.

**How:** [25-auth-piv.md](architecture/25-auth-piv.md); [REFERENCES.md](sources/REFERENCES.md).

**Hash:** `4fe1b7048cda8c3f0dd0a794ce69413ae77156ae`

## 2026-12-15 — Official console + always-on OpenAPI docs

**What:** `/official` registration admin (propose, pending inbox, endorse, cutoff, lookup, mirror). No hard-delete. Static API docs generated from `zte-cqrs.yaml` on every CI run; FastAPI `/docs` serves that YAML.

**Why:** Clerks cannot live in curl. Specs that are not generated become a second dialect.

**How:** `ListPendingProposals`; `clients/web/src/Official.jsx`; `scripts/generate_api_docs.py`; CI `openapi-docs`.

**Hash:** `42a3bf8ec9c642f52ac8d98f18df0dcdfdfa5857`

## 2026-12-15 — Registration attacks, ACK web, Fabric 2.5.16 pin

**What:** Toxic-office HTTP fixtures; React+Tailwind ACK/public board; Hyperledger Fabric 2.5.16 LTS pin plus thin JSON `LedgerDriver`.

**Why:** Coding the roll without attack tests is a clerk database. ACK UI must not become a receipt. Fabric version must not float.

**How:** `tests/harness/test_registration_attacks.py`, `clients/web`, `infra/fabric/VERSION`, `fabric_ledger.py`.

**Hash:** `7a551346b64fd03149f0999d03bc0d73e8e22dc1`

## 2026-12-15 — Footnotes and official source links

**What:** Canonical bibliography plus inline links / footnotes for NIST CDFs, VVSG 2.0, HAVA, VRA §208, FIPS 201-3 / SP 800-73, RFC 9562, FIPS 180-4, eSCL, PWG 5100.17, TWAIN Direct.

**Why:** Architecture notes named standards and statutes without URLs. Reviewers must reach the instrument, not a paraphrase.

**How:** [docs/sources/REFERENCES.md](sources/REFERENCES.md); first-mention links in notes 00, 03, 06, 08, 10, 19, 22, 25 and related files.

**Hash:** `44119df50e5d7ab6164ca8e69b70b779c060f79b`

## 2026-12-15 — Hygiene: AirScan later; start registration Implementer

**What:** Note eSCL/AirScan as first live ImagingDriver (capture slice). Registration vertical starts: CQRS HTTP + DuckDB fake.

**Why:** Network scanners already speak image APIs. Do not wait to invent one. Registration is the highest-value toxic-office target.

**How:** [08-capture.md](architecture/08-capture.md), [ImagingDriver.md](contracts/drivers/ImagingDriver.md); `services/registration`.

**Hash:** `c13c951bd43bdeb4e7c391ce7a9bfcc6f3bcd984`

## 2026-12-15 — Tie epsilon half threshold; distinctive emoji allow-list

**What:** `mark_fill_tie_epsilon = 0.5 * mark_fill_threshold`. Official emoji **allow-list** of very distinctive glyphs (no frown-vs-smile squinting). Off-list is a designer reject.

**Why:** Tie slack scales with the mark floor. Voters must read sequences at a glance, not as facial micro-expressions.

**How:** [21-governance-knobs.md](architecture/21-governance-knobs.md), [28-emoji-sequences.md](architecture/28-emoji-sequences.md); gist #15.

**Hash:** `fb2679addb796e1fb4c07999e2e394ff083ab334`

## 2026-12-15 — Emoji slots + designer lookalike reject

**What:** Design goal [28-emoji-sequences.md](architecture/28-emoji-sequences.md): party slot, candidate slot, uniqueness slots. Ballot creator rejects lookalikes. Shirt remains IRL.

**Why:** Fake Dan Sullivan is a same-name / shirt-confusion attack. Structured official sequences plus designer reject. Clothing is statute.

**How:** Note 28; gist #13; `ZTE.EmojiSequence.sequence` min 2 with slot order.

**Hash:** `7ba229bf779d6516bf46fc6c052fbc2d147a194a`

## 2026-12-15 — Known red-team catalog; IRL vs software; want attack tests

**What:** Crowd-sourced and academic attacks in [RED_TEAM.md](RED_TEAM.md). Lookalike emoji and sole-office custody are **IRL** (operator uniqueness, dual-control). Want Python unit tests that inject DETECTED / patched rows.

**Why:** Agents must not re-litigate known rows. Software cannot police a shirt or a captured physical office. Tests should lock the detection signals.

**How:** [docs/RED_TEAM.md](RED_TEAM.md); [18](architecture/18-policy-out-of-band.md); gist #12.

**Hash:** `1865e44f554c207588021e93868af2aa545a7933`

## 2026-12-15 — Door-count, NSA writers, scanner floor, legislative freeze

**What:** Endorsement explained as co-signature. Writers: NSA-evaluated PIV hardware. Precinct close is door vs paper vs processed sheets. Scanner vendor floor 300 dpi / 2 px / 1 px. Operator knobs public. `party_id` is election-definition. Freeze cutoff legislative. Drop invented WAN / synthetics / observer-body / booth-protocol work.

**Why:** Human-factors answers, not extra product. Gist "scanner totals" was sloppy; counting is separate.

**How:** Notes 08, 10, 14, 15, 19, 25, 27; gist #10.

**Hash:** `5da5971023bf92f5eaca68cfd1b561f2f94b519e`

## 2026-12-15 — Gist baseline #9

**What:** Public gist now includes vote-box dual-scan, optional canary checksum (`E`+`U`, government on/off), envelope canaries, and mulligan as a government decision with pay-anyway.

**Why:** The gist is the portable spec. This repo's stack is implementation.

**How:** [docs/sources/election-infrastructure-gist-raw.md](sources/election-infrastructure-gist-raw.md). GitHub gist updated.

**Hash:** `b5b15812dbfb061187b4b108a196ce586570458a`

## 2026-12-15 — Optional checksum; government decision list

**What:** Checksum is a jurisdiction optional (default off). New [27-government-decisions.md](architecture/27-government-decisions.md).

**Why:** One list for mulligan, knobs, envelope, parties, freeze cutoff.

**How:** Notes 11, 21, 22, 23, 27.

**Hash:** `ec72e6c4d6d23a9034bda5cc4dc97aefa9722667`

## 2026-12-15 — Mulligan discretion, shufflers, composite ballot id

**What:** Detection is published; mulligan is a government command; bad actors pay either way. Physical vs virtual shufflers. Two-part checksum key `E || U`.

**Why:** Re-run is political (materiality, cost, which race). Capture shuffle is a hopper. Paper unique alone must not unlock the digital row.

**How:** notes 10, 18, 22, 26; sequence 07.

## 2026-12-15 — Gist/architecture reconcile

**What:** First-name frequencies (sex proxy) beside last-name (ethnicity proxy) on BB and clients. Canaries: walk-up + hourly envelope; spoiler speech loses to paper. Officials: FIPS 201 PIV. Protocols language-independent; gRPC optional second binding. Scanner live path stays boxes; qualification may be stricter.

**Why:** Cannot implement registration until the red-team gist and the notes tell the same story.

**How:** Notes 23 rewrite, 25-auth-piv, 04, 17, CHOICES, OpenAPI command names, `ZTE.FirstNameFrequencyReport`, `ZTE.CanaryClaim`. Public gist is baseline #8.

## 2026-12-15 — Election-infrastructure gist as source

**What:** Added provenance note and snapshot of gist `twinforces/d99236e3da06118ee14506f6979997e5` (DESIGN BASELINE 2026-11-27 #7).

**Why:** The Grok ORIGIN-PROMPT distilled that gist and never cited it. Registration work should trace to the baseline, not look invented on 2026-12-15.

**How:** [docs/sources/election-infrastructure-gist.md](sources/election-infrastructure-gist.md). Architecture notes still win on later locks (WireBallot, coupons, ACK-only personal view).

## 2026-12-15 — Canonical design choices

**What:** Added `docs/architecture/CHOICES.md`: locked picks with why, refused alternatives, and pointers. README reader step 1.

**Why:** A canonical list so later implementers do not re-litigate DuckDB, Redis, YAML forests, native mobile, or 3-of-5.

**How:** Index only; numbered notes remain the detailed spec. ORIGIN-PROMPT stays historical.

**Hash:** `f83ce581798d15039ebde66b677de101808d027f`

## 2026-12-15 — DuckDB not Postgres

**What:** Local non-ledger store is DuckDB (embedded file). Removed Postgres from Compose.

**Why:** Ledger holds permissioned truth. Postgres was a second always-on database we do not need.

**How:** [docs/architecture/24-local-store.md](architecture/24-local-store.md).

**Hash:** `037f4c658d4e771b40053978a266e0881d0712fb`

## 2026-12-15 — ORIGIN-PROMPT historical intent

**What:** Added `docs/ORIGIN-PROMPT.md` (verbatim first prompt, later overrides table, session decisions without their own notes).

**Why:** The spec lives in architecture notes; the prompt still explains why the pass started.

**How:** README reader step 7. Not a second spec.

**Hash:** `131972d97c9a3e680c1fb087566a9f05666b8b3b`

## 2026-12-15 — Canary coupons and Patriots

**What:** Public ledger canary coupons. Real parties redeem with one hardware key. Unaffiliated volunteers are virtual party **Patriots** (`party_id=patriots`), auto-redeemed in chaincode on check-in after prior intent. No NGO. Page-id after image commit.

**Why:** Office-issued canaries are self-graded. Party bless was an unnecessary gate for citizens. Auto-sign is a chaincode rule, not a drawer key.

**How:** [docs/architecture/23-canary-oracle.md](architecture/23-canary-oracle.md), coupon types, sequence 03.

**Hash:** `63dc0fb17c9b8ca449fbcfa1d9fbcc44e92f375c`

## 2026-12-15 — Decision lock-in

**What:** 3-of-5 endorsement with withholding-as-attack; native Swift/Kotlin; counters C++/Go/Rust; SHA-256 of file bytes; canonical public ballots with substitution; stray marks forbidden outside selection regions; canary 1*party*hour per precinct; MIT; Redis Streams; Mark/No-Mark `ZTE.WireBallot`; Fabric as first ledger because it exists; YAML forests with class tags; ordinary personal-view ACK only.

**Why:** Close Architect questions that would otherwise leak into the first Implementer slice. Hard-delete remains a bug, not a GDPR button.

**How:** docs/architecture/15–22 plus `ZTE.WireBallot`, `ZTE.ElectionKnobs`, `ZTE.UuidV7`. Pretty flow-style YAML on disk; compact JSON on the wire.

**Hash:** `af958d842892662f6410a1588f01662a1a0f8b83`

## 2026-12-15 — Architect skeleton

**What:** Created public GitHub repository `twinforces/zte`. Landed architecture notes, NIST CDF JSON snapshots, ZTE extension schema, CQRS OpenAPI stub, driver Why-notes, sequence diagrams, and empty service/client placeholders.

**Why:** Zero-trust election design must be reviewable before any counter, scanner, or ledger code exists. Paper remains ground truth; types start from NIST so later interchange is not a translation project.

**How:** `git init` inside `~/Development/zte` only. `gh repo create zte --public`. Vendored VRI, ERR v2, CVR, EEL, and Ballot Definition JSON at pinned SHAs. Did not vendor XML onto the wire.

**Hash:** `284f745951bf785dc91e0f533f39eac3a1ef79eb`
