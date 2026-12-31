# Glossary

Plain words for tokens that keep showing up in the notes. This is not the spec. Locked rules stay in [00](architecture/00-invariants.md) and [CHOICES](architecture/CHOICES.md). Four stages: [33](architecture/33-stages.md).

## Gate

A **yes/no door**, not a count.

**Dual-scan gate:** two cameras must agree on filled vs empty vote boxes, or the pair does not commit (`ScanDisagreement`). That agreement is only permission to store the pictures. It is **not** the canvass. [19](architecture/19-wire-ballot.md), [08](architecture/08-capture.md).

## Four stages

| Stage | In English | Not |
| --- | --- | --- |
| **Scan** | Take pictures. Agree they are the same sheet. Store them. | Tally races |
| **Count** | Three independent programs read the pictures and say which ovals are filled | The scanner firmware |
| **Canary** | A few willing voters later prove “this paper, these marks” | A lookup by the printed code for everyone |
| **Audit** | Humans compare paper to the agreed bits | Trusting capture’s gate wire |

## A–Z

**ACK.** Public “you voted, we got it.” No race contents for ordinary voters.

**Adjudication log.** Public record of original occupancy bits vs two-party on-screen readings. Paper stays. A split is DETECTED, not a silent majority. Remake would be new paper.

**Card inventory.** Sheets in a tote or hopper, by ScanStation and pass, with unique `U`s. Persons ≈ paper ≈ processed. Not scanner contest totals.

**Phase checklist.** Five election-phase lists (pre-election, L&A, poll worker, election night, retain and remove). Product JSON plus a county overlay file. A tick names who claimed the work; it is not proof.

**Ballot box.** Anything that saw the marked paper or the full scan: hopper, commodity eSCL scanner, capture RAM, permissioned original PNG. ACL on the file is not the same as the machine never seeing `U` next to ovals.

**Bulletin board.** Public copy of commitments, events, aggregates. Not the permissioned ledger.

**C.** High-entropy coupon on a **canary slip**, not on the ballot. Scanners never read it.

**Canary.** Ordinary paper plus a scarce slip. After scan commits, the voter may reveal `C` and `U`. Public page is keyed by checksum of both, not by scanning the printed QR. [23](architecture/23-canary-oracle.md).

**Canonicalize / orient.** Warp a crooked platen or ADF photo onto the style grid using fiducials so overlay boxes land on the real QR and ovals.

**Canvass.** The official interpretation of marks. In ZTE that is the **triple count**, published as `OccupancyWires`, not capture’s gate JSON.

**Capture.** Scanning service: cameras, commit, strip, publish. Not counting.

**Commit.** Dual-scan pair accepted. Ledger/bulletin get an `ImageCommitment` (hash of the file) **before** the public picture goes out.

**CounterDisagreement.** C++ / Go / Rust did not emit the same `WireBallot` list. Scanners already succeeded. Sheet may become **Uncountable**.

**Crypto Fairy.** Who/what/where crypto behind the curtain (MSP, TLS). Not paper, observers, or door≈paper. [grok.me](https://zero-trust-elections.grok.me).

**CVR / ERR.** NIST cast-vote-record report and election results reporting shapes. Built **from** occupancy bits. Not from a scanner total.

**DETECTED.** Published fact that something failed a rule. Software names it. It does not auto-void the race.

**Fiducials.** Printed registration marks (square UL, circle LR) used to orient the photo.

**Fixtures / occupancy paint.** Lab draws a PNG from a **known** `WireBallot` so a counter proves it can read boxes. Not what live capture publishes.

**ImageSubstitution.** Record that the public object is a new file (oriented, overlay stripped), not a silent overwrite of the camera PNG.

**Join.** Named pair of **person** and sheet **`U`**. Needed at close for counts. **Not** a ledger fact. HTTP `VoterSheetJoin` is a throttled console. [22](architecture/22-identity.md).

**Ledger.** Append-only permissioned ink. Replicates every fact it is given. Cannot throttle reads. Do not put voter→`U` here.

**Marginal mark.** Oval fill sitting on the mark/no-mark knob. Two-party occupancy, not OCR. Queue is `MarginalMarkQueue`. Unreadable on the mark station.

**Non-vote.** A mark in a contest that lost (vote-for-1 loser still above the knob). Close-contest gallery includes these ovals.

**Logic and accuracy.** Published hashes of occupancy wires after a zero (all `no_mark`) or a known test deck. Not a results tape.

**Mulligan.** Re-run the contest. **Government** decision, not an automatic handler. [10](architecture/10-audit-ops.md).

**Occupancy.** Is this oval dark enough to count as filled? Bits, not names of winners.

**OccupancyWires.** The agreed occupancy JSON after the triple matches. What RLA reads against paper.

**Original.** Camera PNG with QR and marks. Permissioned. Never deleted. Not the public gallery file.

**Overlay.** Variable ink on top of the cached **style**: unique `U`, QR, maybe page code. Style is the shared contest layout.

**Paper.** Ground truth. Pictures and JSON are evidence about paper.

**Poison pack.** Extra printed sheets mixed in so a camera cannot tell “this one is special.” Not a public identity.

**Public raster.** Oriented camera photo with overlay **stripped** (QR/`U` white-out). Marks stay. No occupancy cartoon.

**Record history.** Official join of facts that mention a record id: who (card), what, when, why, from (server-seen IP), browser (User-Agent). Not Fabric key versioning. Queries do not write.

**RLA.** Risk-limiting audit: draw committed sheets, humans read paper vs **OccupancyWires**.

**ScanDisagreement.** Two cameras disagreed on boxes. **No commit.** Different from Uncountable (count failed after a good scan).

**Selection region.** Oval (or write-in occupancy box) in the ballot definition. Ink outside is a **stray**; none are allowed.

**Strip.** After orient, white-out overlay rects on the **published** copy. Do not scribble the original camera file.

**Style.** Cached empty ballot face (contests, ovals, instructions). Print = style + overlay.

**SystemIdentification.** Public query of product, ledger, Fabric version, occupancy counter **source and binary sha256**, and published style hashes. Not an EAC cert sticker. Answers “which binary counted” without a clerk memo. The public board shows it.

**SignedHashValidation.** Public TA3.2-E digest (`report_sha256`) of those occupancy hashes plus published style yaml hashes. Hex in clerk glass. Empty binary is Don't Know. Not check.voting.works.

**HardwareInventory.** Public CM-8 / VVSG 2.0 14.3-C bill of materials from typed walks (`RecordObservedConfig`). Photo `png_sha256` is evidence, not OCR. Empty firmware is Don't Know. Distinct from `CardInventory` (totes / unique U).

**SoftwareInventory.** Public VVSG 2.0 3.2-D installed-software list (`GET /queries/SoftwareInventory`). Occupancy binaries plus harness runtime. Empty binary is Don't Know. Distinct from HardwareInventory (boxes) and SignedHashValidation (one hex).

**GenerateTestDeck.** Government command that issues ordinary L&A sheets. The scanner is not told they are tests. `tag_scanner` is refused.

**Don't Know (TA).** A VVSG Test Assertion row we slurped and have not implemented. Honest silence (Exodus 20:7). Not a pass and not a refuse.

**Closed LAN.** VVSG 14.2-E invariant: the voting system does not join an e-pollbook or the internet. Lab Compose is not a county air gap. Kitchen eSCL radio is Don't Know for 14.2-C.

**TDP books.** Five maps (admin, user, operator, maintenance, BOM) plus a public CDF/logs/barcodes booklet. Not a VSTL technical data package freeze.

**Named vouch.** Ledger fact that a live key is why another key exists (`vouched_by` on `ZTE.HardwareKeyEnrollment`). The command matrix is the ceiling; `may_commands` and `may_enroll` are subsets. Not hidden Trust Over IP vetting. Not a Users/Groups admin. Revoke does not cascade.

**Toxic office.** Default threat: clerks and capture hosts may cheat or leak. No role is trusted for correctness.

**U.** Random unique code printed on that sheet (UUIDv4). QR is a **signature over `U`**, not encryption. Anyone with the paper can read `U`.

**UncountableSheet.** Counters (or a clerk for torn/blank stock) cannot commit a count. Cameras may already have committed.

**Vote-for.** Geometry saying how many marks win in that contest. Vote-for-1 picks the most-filled oval above threshold.

**WireBallot.** JSON: sheet id plus mark / no-mark per oval. Capture uses one as a **gate**. Each counter **emits** one as the canvass input. Same type, two jobs. [19](architecture/19-wire-ballot.md).

**Write-in.** Occupancy oval on the wire. Handwriting is a permissioned crop for humans. No OCR.

**Zero-trust (here).** Do not give the office a correctness privilege. Detection is enough; paper still wins.
