# 10 — Audit and operations

## Why

Stage map: [33](33-stages.md). Sequence: [07-rla-mulligan.mmd](../sequences/07-rla-mulligan.mmd).

RLA, observers, and mulligan are the human half of zero-trust. Software must make the honest path easy and the dishonest path loud.

Known attacks already run: [RED_TEAM.md](../RED_TEAM.md). Lookalike **official** sequences are a designer reject ([28](28-emoji-sequences.md)). Lookalike **shirts** and sole-office paper capture are IRL. Registration and capture DETECTED rows have harness fixtures; IRL shirt / sole-office are not software tests. Count-triple DETECTED rows wait.

## Dashboard

Aggregates (ERR), reconciliation (**1 person = 1 successful vote**; door ≈ paper ≈ committed unique `U`; voids and the rest are logs; in-person overrides mail), canary hit rates, provisional rates, last-name and first-name frequencies, **command×PIV** rates. Backed by OpenSearch queries and `GET /metrics` `by_actor`, not by trusting a single counter process or one Fabric world state. [30-ledger-audit.md](30-ledger-audit.md). Do not reconcile against scanner contest totals; scanners have none. Existing-system ballot accounting (EAC, VVSG 1.1.9 reports, DS200 public count, Hart Verity poll-book recon) is mapped in [29-ballot-reconciliation.md](29-ballot-reconciliation.md).

## RLA

Sampler/expander over committed image ids (ballot comparison against paper). **Risk limit `alpha` is a governance knob**, not an architecture constant. Stratification lists too. See [21-governance-knobs.md](21-governance-knobs.md). Slice: `services/audit/rla.py` plus Go/Rust HTTP (`services/audit/http-go/`, `http-rust/`). `POST /commands/DrawRLASample`, `ExpandRLASample`, `RecordRLAComparison`, `GET /queries/RLASample`. Seed and sample list are public. A clerk-picked list that does not match the seed is DETECTED. Two humans read paper occupancy against the **agreed** CVR bits from counting (`OccupancyDriver` → `OccupancyWires`). Live audit uses `ZTE_COUNTING_URL` (Go `-counting`). Audit also serves `GET /queries/OccupancyWires` from that driver. A clerk-supplied `cvr_wire` on the comparison command is 400 `clerk_cvr_forbidden`. Missing agreement is 409. Split readers or paper≠CVR is DETECTED and published (`ZTE.RLAPaperDisagreement` / `ZTE.RLADiscrepancy`). `GET /queries/RLADiscrepancy` reads paper≠CVR. `GET /queries/RLAPaperDisagreement` reads split paper readers. Expansion is a command; mismatch does not auto-expand or mulligan. Auditors may also fetch original marked PNG vs canonical substitution vs paper (public cannot fetch originals). `pytest tests/harness/test_rla_sample.py tests/harness/test_audit_http_native.py`.

## Early public commitment

Hashes of image batches and ballot definitions publish as soon as they exist, so a later rewrite is visible.

## Detection vs mulligan

Software **detects** (disagreement, failed canaries, dual-scan systematic mismatch, observer reports). It emits facts (`ZTE.DetectionEvent`, evidence ids) on the ledger and the bulletin board. That is enough for **future elections** and for naming **bad actors**.

A **mulligan** (re-run the race) is a **government decision**, not an automatic handler. The race may not matter, the error may be too small, they may refuse the cost. `POST /commands/TriggerMulligan` is that decision, recorded. Software does not void a contest because a detector fired.

**Bad actors still pay** even if there is no re-run. The double-cost fine (and any smaller statutory penalty) is policy collection, not a "we skipped the mulligan so nobody owes." Amounts stay out of code. [18-policy-out-of-band.md](18-policy-out-of-band.md).

## Phase checklists

Five product phases: pre-election, logic and accuracy, poll worker, election night, retain and remove. County copy is an overlay file (`docs/contracts/overlays/phase-checklists-nh.json`), not a fork of the product. `GET /queries/PhaseChecklists` is public. `POST /commands/CheckPhaseItem` records who/when/why. A tick is a named claim. It does not prove the work happened. A toxic captain's false list is DETECTED the same as any other false report. L&A hashes stay `LogicAndAccuracy`; the checklist is the human procedure around those hashes. Clerk glass: `/official/checklists`. `pytest tests/harness/test_phase_checklists.py`.

## Signed hash and VVSG map

`GET /queries/SignedHashValidation` is public TA3.2-E hex (`report_sha256` of occupancy and published style hashes). Empty binary is Don't Know. OfficialShell shows it on every desk. `GET /queries/SoftwareInventory` is 3.2-D installed software. Test Assertions v1.4 live in [vvsg-2.0-ta.json](../contracts/vvsg-2.0-ta.json): pytest pass, na, refuse, or **dont_know**. Exodus 20:7: do not swear we certified 326 pages. ZTE is not a VSTL. Closed LAN: [closed-lan.json](../contracts/closed-lan.json). TDP maps: [tdp](../tdp/README.md). `pytest tests/harness/test_signed_hash.py tests/harness/test_vvsg_2_0_ta.py tests/harness/test_software_inventory.py tests/harness/test_closed_lan.py tests/harness/test_generate_test_deck.py`.

## Observer/captain intake

Dual-party reports. Stored, listed on the bulletin board at a non-identifying summary grain, full text permissioned. Command body is `SubmitObserverReport`. `GET /queries/ObserverReportIndex` is counts, never `text`. Do not invent extra observer-body types. Slice: `services/audit/app.py`. `pytest tests/harness/test_observer_report.py`.

## Assisted marking

Already defined in law ([Voting Rights Act §208](https://www.law.cornell.edu/uscode/text/52/10508): voter designates an assistant of their choice; [52 U.S.C. § 10508](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title52-section10508&num=0&edition=prelim)) and in the gist (both-party observers present; log voter, assistant, observers). Software records that log. Do not invent a new booth protocol.

## Sources

- VRA §208: [52 U.S.C. § 10508](https://www.law.cornell.edu/uscode/text/52/10508) (House: [uscode.house.gov](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title52-section10508&num=0&edition=prelim)).
- Catalog: [REFERENCES.md](../sources/REFERENCES.md).
