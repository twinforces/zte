# Lane EMS feature mine (ES&S then ClearVote)

Named capabilities from **public** test reports, certificates, county memos, one operator guide, and one RFP answer. Not the spec. Do not paste vendor manuals into the tree. Full operator books are mostly customer-portal / TDP-USB; ask Lane or Oregon for the TDP they received.

Lane’s two **voting-system** vendors: **ES&S** (~2011–Aug 2016) then **Clear Ballot ClearVote** (Nov 2016–now) on COTS **Fujitsu** (later Ricoh) cameras. Fujitsu is not an EMS.

## What actually downloaded (2026-12-24)

| Got | Missed |
| --- | --- |
| EAC ClearVote **2.5** [test report](https://www.eac.gov/sites/default/files/2025-09/ClearVote%202.5%20Test%20Report%20TR-01-01-CBG-07-01.03.pdf), [test plan](https://www.eac.gov/sites/default/files/2024-08/ClearVote%202.5%20Test%20Plan%20TP-01-01-CBG-07-01.01.pdf), [scope](https://www.eac.gov/sites/default/files/2025-11/Certificate_and_Scope_of_Conformance_CBG_CV_2.5.pdf) | ClearCount Election Administration Guide / Scanner Operator Guide / Reporting Guide **bodies** (TDP 100004, 100013, 100070) |
| WA SOS [ClearVote 2.3 application](https://www.sos.wa.gov/sites/default/files/2023-06/ClearVote_2.3_Application.pdf) (product description) | Oregon TDP USB |
| Lane BCC [2016 memo](https://cdnsm5-hosted.civiclive.com/UserFiles/Servers/Server_3585797/File/Government/BCC/2016/2016_AGENDAS/071216agenda/T.8.B.pdf) / [2022 memo](https://cdnsm5-hosted.civiclive.com/UserFiles/Servers/Server_3585797/File/Government/BCC/2022/2022_AGENDAS/060722agenda/T.5.B.2.pdf) | Live Lane ClearCount **binary** version in writing |
| ES&S [DS850 Operator’s Guide](https://www.auditelectionsusa.org/wp-content/uploads/2018/12/Exhibit-24.DS850-Operator%E2%80%99s-Guide-ESS-2.26.2014..pdf) (2014, software 2.10) | Electionware Vols I–VI (listed on EAC EVS 6.0.2.0 Attachment C, not hosted as public PDFs) |
| Cuyahoga 2018 Clear Ballot survey (prior extract; live URL rejected this pull) | |
| EAC [EVS 6.0.2.0 TDP listing](https://www.eac.gov/sites/default/files/voting_system/files/Attachment_C_-_ES_S_EVS6020_Documentation_Listing.pdf) | |

A Verified Voting “ClearCount Election Administrators Guide” PDF is online but **font-encoded**; text extract is garbage. Do not treat it as mined.

## Cecile / Lane version pin

EAC ClearVote 2.5 scope (issued **19 Nov 2025**, cert **CBG-CV-25**) lists proprietary software:

- **ClearCount 2.5.8**
- ClearDesign 2.5.9
- ClearAccess / ClearMark 2.5.6
- ClearCast / ClearCast Go 2.5.3

TDP doc **100004** Election Administration Guide is also version **2.5.8**. A file header that says ClearCount 2.5.8 can be the **certified tabulator**, not only a manual revision. Oregon **2.5-OR** (Aug 29 2024) was approved for **Multnomah** and coordinating jurisdictions. Lane still has to say which package counted Nov 3 2026.

COTS cameras on that 2.5 cert include Ricoh **fi-7600** and **fi-8950**. Cuyahoga 2018 quoted Fujitsu **fi-6800** / **fi-6400**. Lane 2016/2022 memos only say “Fujitsu,” four units.

## ClearVote named features (central count = Lane)

From EAC scope, WA 2.3 app, Lane memos, Cuyahoga survey.

**Layout (ClearDesign).** Import geography and contest rules (vote-for *n*). Try column count and card length. Languages. **70+ / “over 90” proofing reports.** Digitally signed PDF packages for the printer. Exports **BDF** (ClearCount) and **ADF** (ClearAccess). Contest rotation (2.3 added three methods). Card footer placement, page-number macros. HTML ballot for BMD.

**Scan/tab (ClearCount).** Closed isolated Ethernet: CountServer + ScanStations (USB scanner) + admin stations. Tabulator on each ScanStation sends **results and card images** to the central DB. **Digital** sort of undervotes, overvotes, write-ins, unreadable, blank — Cuyahoga: physical outstack **not required**. Classify each oval: vote / overvote / undervote / **non-vote** (marks in a contest that lost). **Vote visualization** for close contests. On-screen adjudication of overvotes, undervotes, write-ins, marginal marks; **keep original paper**. Lane 2022: three adjudication stations, **two-member boards of different parties**, **tracking log of original vs adjudicated**. Write-in resolution is computer review, not OCR. Dashboard; Statement of Votes Cast; filters (precinct, counter group, contest, ScanStation, **card inventory**); web / PDF / download / one-click XML. Colorado-shaped CVR zip (2.3). Ballot images saved on CountServer while scanning. Merge ClearCast USB only if HMAC/hash valid.

**Limits tested on ClearVote 2.5 (not Oregon law).** Precincts 3200; contests 3200; choices/contest 300; vote positions/side 420; card styles 3200; contests/style 60; vote-for 50; write-ins/contest 50; languages 15; cards/ballot/language 5; central scanners/network **10**; cards/central device **4,000,000**.

**Contest kinds (VVSG 1.0 declaration).** General, closed/open primary, N-of-M, precinct splits, ballot rotation, straight-party, RCV, party preference, top-2, presidential delegate, group voting, recall (yes/no), top-2 IRV, cross-party endorsement, write-in. **No** cumulative. **No** proportional. **No** all-in-one DRE. BMD and precinct scanner **yes** (Oregon VBM does not need ClearCast).

**2.5 additions that matter.** RCV through ClearCast/ClearCount/ClearMark; RCV CVR zip for **RCTab**; XML reports with rank filter. (Oregon RCV is local, not the 2026 Lane general.)

**What Lane told the board they were buying (2016).** Stop mass **paper enhance/duplicate** (~7,000 set aside May 2016: >5,100 enhanced, ~1,000 duplicated, ~1,000 unreadable off the ES&S 850). Adjudicate as soon as scanning starts. **Keep the original ballot.** That is the contrast for box **ED-1044**: ask whether “remade” means duplicated stock or logged on-screen adjudication.

## ES&S named features (Lane’s previous central scanners)

DS850 Operator’s Guide (2014) is a **tabulator**, not Electionware. Election definition arrives on USB from Electionware.

**Physical outstack.** Divert bins for processed / not-processed; conditions include undervote-contest, overvote, crossover, write-in, invalid ID, unreadable, ballot long. CVRs for processed bin are collected; not-processed may be excluded.

**Reports.** Zero, Results, Batch/Bin, Precincts Processed, System Readiness, Ballot Style Counts. Export results, files, backup, **audit log**. Clear all results or one precinct.

**Electionware TDP volumes (not downloaded).** Admin, Define, Design, Deliver, Results, Appendices. Also Ballot Production Guide, EMS server/client secure setup, Event Log Service. Mine those only if Oregon/Lane produces the USB.

Lane 2016: they kept talking about **ES&S ballot-on-demand** in the same memo as the Clear Ballot buy — BOD may have been a leftover printer path, not the tabulator.

## ZTE map (have / refuse / leftover)

| Vendor capability | ZTE |
| --- | --- |
| Pictures of paper; original kept | Have. Public raster is oriented + overlay stripped. Original permissioned. |
| Dual independent cameras agree boxes | Have as **gate**, not the canvass. |
| Three counters emit occupancy | Have. Vendor tabulator on the ScanStation is one stack. |
| NIST CVR from occupancy | Have. Not from scanner totals. |
| Write-in occupancy + human crop/cure | Have. No OCR. |
| Overvote / undervote / blank as bits | Have. |
| N-of-M / vote-for | Have when geometry carries `vote_for`. |
| Languages | Have a matrix; not ClearVote’s 15-language cert list. |
| Closed primary / party catalog | Have. |
| Statement of votes / ERR aggregates | Have from **door facts + agreed occupancy**, not ScanStation totals. |
| Adjudication **tracking log** (original vs changed bits) | Have: `AdjudicationLog` plus two-party mark station. |
| Card / box / ScanStation inventory | Have: `CardInventory`. PrecinctClose is still persons/paper/processed `U`. |
| Equipment / firmware inventory (VVSG 14.3-C, CM-8) | Have: public `HardwareInventory` plus `/official/hardware` typed walk and photo hash. Not SNMP SET. |
| Vote visualization of **non-votes** | Have: `CloseContestGallery`. |
| 70–90 proofing reports | Ten named reports, not that catalog. |
| BDF/ADF interchange | Refuse as EMS SQL/vendor file as truth. Ballot Definition JSON is the floor. |
| RCV / IRV | Leftover. |
| Straight party / rotation / splits | Split: party on the face; rotation/splits not table-stake. |
| Physical outstack bins | Refuse as the live contract. Dual-scan mismatch is ScanDisagreement; uncountable is counters/clerk. |
| Scanner contest totals / Results tape as canvass | **Refuse.** |
| BMD / ClearAccess as ground truth | Refuse DRE. Printed BMD paper is paper. |
| Cumulative / proportional | Refuse / unused. |
| Logic & accuracy zero report | Have: `LogicAndAccuracy` hashes of occupancy wires. |

## Work order (priority)

Lane already pays about **$60–80k/year** for ClearVote maintenance (`22-06-07-02`: $61k–$69k/year through 2025–27). That money buys clerk desks plus logs. Nov 3 still could not produce a three-way close or say which binary counted. The product is those desks **with** the logs public.

Do **not** clone 90 proofing reports or a tallying ScanStation. Hardware SKUs stay on [implementation.html#not-yet](../demo/implementation.html#not-yet). Native iOS/Kotlin last.

**P0 — sell the close they cannot answer**

1. **Box / card inventory** on clerk glass: hopper or tote id, sheet count, unique `U`s, ScanStation/pass. Public rollup is still persons ≈ paper ≈ processed, never scanner contest totals. Landed as public `GET /queries/CardInventory` and `/official/inventory`.
2. **Two-party adjudication log:** original occupancy vs changed bits, both readers, timestamp. Paper stays. This is ED-1044: remake vs on-screen change. Landed as public `GET /queries/AdjudicationLog` (still `RecordBallotInterpretation`; same-party 409).
3. **`SystemIdentification` query:** vendor-style name, software versions, style hash, counter hashes. Cecile’s ClearCount 2.5.8 question as a first-class fact. Landed as public `GET /queries/SystemIdentification` with C++/Go/Rust `source_sha256` and `binary_sha256` (null if that binary is not on the host). Public board paints it. TA3.2-E combined hex is public `GET /queries/SignedHashValidation`.
3b. **Hardware / firmware inventory:** typed about-box walk, photo hash, Don't Know firmware, public CM-8 report. Landed as `GET /queries/HardwareInventory` and `/official/hardware`. Distinct from tote `CardInventory`.

**P1 — the $80k EMS desk**

4. **Marginal-mark station** (extend write-in cure): overvote, undervote, unreadable, non-vote. Two different-party seats. Split is DETECTED, no silent majority. Landed as public `GET /queries/MarginalMarkQueue` plus clerk `/official/marks`. Same `RecordBallotInterpretation` two-party occupancy. Go/Rust compute oval fill from the committed PNG (white empty, ellipse inset 6); dual-scan still compares client wires.
5. **Close-contest mark gallery:** all ovals in one contest, including non-votes. Filter by contest. Dunes 1-vote races. Landed as `GET /queries/CloseContestGallery`.
6. **Logic-and-accuracy zero + test-deck report** as a published object (hashes, not “trust the tape”). Landed as `GET /queries/LogicAndAccuracy`.
7. **Ten proofing reports**, not ninety: contest/option roster, vote-for, page/column, oval count vs definition, similar-name emoji, language completeness, style hash, overlay `U` sample, precinct-to-style map, printer PDF hash. Landed as `GET /queries/ProofingReports` and `/official/proofing`.

**P2 — cert-shaped later**

8. Ballot Definition JSON export as the BDF analog (already the floor; shop package). Landed as `GET /export/ballot-definition.json` (`ZTE.BallotDefinitionShopPackage`). YAML forest remains authoring. Not vendor BDF.
9. Split precincts / ballot rotation as style hints. Landed as `AssignStyleContest` `rotation_index` and `split_of`; ListBallotStyles copies `split_of`; layout rotates option order.
10. RCV only when a jurisdiction has it (not the 2026 Lane general). Landed as occupancy unreadable when `VoteVariation` is `rcv`. Oval fill is not a rank. Lane 2026 seed stays n-of-m. Not RCTab.
11. Accessible **printed** BMD path (paper out). Not DRE. Landed as `IssueBallotSheet.printed_from` (`precinct` / `mail` / `bod` / `bmd`). Same Ballot Definition, paper out. `dre` is 400 `not_paper`.

**P3 — not this product**

Scanner Results totals. Physical outstack as the live contract. Electionware/ClearCount SQL as the canvass. OCR write-ins. 90-report vanity. Precinct ClearCast for Oregon VBM.

## Next records (if mining continues)

1. Lane/Oregon public records: TDP **100004, 100013, 100070, 100021, 100041, 100046** plus “which ClearCount counted Nov 3.”
2. ED-1044: remake = paper duplicate vs adjudication log.
3. Electionware volumes only if someone produces Attachment C files; do not scrape paywalled ManualsLib bodies into git.
4. Lane Open Media search: [lanecounty.ompnetwork.org/search?query=election](https://lanecounty.ompnetwork.org/search?query=election). Board packets include Elections Updates; **December 15 2026** morning meeting item **9.b** is Gong’s 191,301 report.

Oregon voting-system index: [sos.oregon.gov/elections voting systems](https://sos.oregon.gov/elections/Pages/voting-systems.aspx). Schema humility: [SCHEMA_SUPERSET.md](../architecture/SCHEMA_SUPERSET.md).
