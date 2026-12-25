# 09 — Counting

## Why

Stage map: [33](33-stages.md). Sequence: [06-triple-count-agree.mmd](../sequences/06-triple-count-agree.mmd).

One counter is a vendor. Three counters that disagree are a detection. Agreement is not "the office picked a winner."

**Interim milestone:** once the system can **generate official paper ballots**, hand counting is a complete election path. Paper is already ground truth. Scan, scrub, and the C++/Go/Rust triple are accelerators and detection, not a prerequisite for a canvass. Write-ins at that table are humans reading the crop, not software.

## Triple `CounterDriver`

Each implementation consumes published images (oriented camera, overlay stripped) and must also pass the **generated PNG suite** for every `ZTE.WireBallot` variant of each style (qualification fixtures). Output:

- NIST [`CVR.CastVoteRecordReport`](https://doi.org/10.6028/NIST.SP.1500-103)
- [ERR](https://doi.org/10.6028/NIST.SP.1500-100r2)-shaped contest aggregates
- Hash of the per-ballot interpretation log

Independent stacks: **C++**, **Go**, **Rust**. Boring Image Rectangles (C++) is allowed for [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of stored file bytes and selection-region geometry only. Mark classification and JPEG decode must not live in a shared library. The public validation suite is the ballot-subsystem image set keyed by wire ballot. Live ordinary input is the **oriented, overlay-stripped camera** PNG. Capture's dual-scan wire is a gate, not this input. Auditors may rerun against originals when checking a substitution.

**Occupancy copies:** C++ counts luma &lt; 128 in the inner-half oval. Go averages darkness in a 0.6-radius ellipse. Rust takes median darkness after a 7 px shrink. None of those is `wire_read.region_fill`. Overvotes stay as bits. Vote-for-1 is inside each binary when geometry carries `vote_for`: most-filled above threshold wins; tie epsilon is half the knob. Missing `vote_for` stays occupancy. `pytest tests/harness/test_{cpp,go,rust}_counter.py tests/harness/test_vote_for_one.py`.

**NIST hashes:** `nist_out.py` builds `CVR.CastVoteRecordReport` and ERR-shaped contest totals from occupancy bits, then SHA-256 of canonical JSON. Frozen `GeneratedDate`. No voter ids on ordinary CVRs. `pytest tests/harness/test_nist_cvr.py`.

Before each counter runs, a **virtual shuffler** permutes the committed set so scan order is not a side channel. `virtual_shuffle.py`; `POST /commands/RecordVirtualShuffle`; `pytest tests/harness/test_virtual_shuffle.py tests/harness/test_counting_http.py`. Physical hoppers stay in the precinct. [26-shufflers.md](26-shufflers.md).

**Virtual Lane election:** skip the ADF. Assign the comic roll to the four E-019 precincts, paint occupancy ovals, record one stray, then pretend a platen: skew −10..+10° and a coin-flip 180° feed (`scan_issues.abuse_scan`). Default path is RegisterVoter, Eligibility, check-in, ballot issued, walkaway, dual-scan commit, PublishImages, and C++/Go/Rust `RecordCounterReport`. `--occupancy-only` skips the door. Native Fabric lab is one peer; pytest stays DuckDB. `python3 scripts/virtual_election.py`. Gallery faces: `--demo-shots`. `pytest tests/harness/test_virtual_election.py tests/harness/test_virtual_plumbing.py tests/harness/test_scan_issues.py`. [virtual-election.md](../virtual-election.md).

## Write-ins

Layout already emits a write-in **oval** (occupancy on `ZTE.WireBallot`) and a `ZTE.WriteInBox` crop. Public ordinary images stay filled/empty bubbles; the handwriting is **not** on the public wire ballot. [19-wire-ballot.md](19-wire-ballot.md).

ZTE will **not** solve reading people’s handwriting. Most elections write-ins are irrelevant and can stay occupancy-only. When a jurisdiction insists on a pre-registered write-in list:

1. Catch occupied write-in ovals.
2. Present the `WriteInBox` crop from the **camera** PNG (`writein.crop_occupied_writeins`).
3. Collect at least two people marking against the pre-registered list (and residual `not_on_list`). Agreement records the choice (`GET /queries/WriteInMarks`). Disagreement is `ZTE.WriteInDisagreement` (DETECTED), readable at `GET /queries/WriteInDisagreement`. No silent majority.
4. **Write-in cure** is humans typing the name (`RecordWriteInCure`). Autocomplete is previously typed names (`WriteInNameHints`). Software does not OCR the crop. Two matching typed names agree; a split is `ZTE.WriteInDisagreement`. Clerk glass `/official/cure`.

`pytest tests/harness/test_writein_humans.py tests/harness/test_writein_http.py tests/harness/test_writein_cure.py`. `POST /commands/CropOccupiedWriteIns` then `RecordWriteInMarks` or `RecordWriteInCure`. Split → 409. Crop GET is permissioned. Do not put optical character recognition in a counter.

Counters tally **successful votes** (counted commitments). VOID / spoiled / provisional-held sheets are not in that total; they stay on the close logs in [29](29-ballot-reconciliation.md).

## Agreement handler

Compares contest totals and, where required, CVR-level interpretation. Agreement -> dashboard shows a single public aggregate with three attestations. Disagreement -> `ZTE.CounterDisagreement` (detection). RLA expansion is an audit command. Mulligan is government. No silent average.

**Occupancy slice:** `services/counting/agree.py` compares three occupancy `WireBallot` lists. Matching bits → `ZTE.CounterAgreement` `agreed`. A flipped box → `ZTE.CounterDisagreement`. No averaged marks. Independent copies: C++, Go, Rust CLIs under `services/counting/agree/` that must match Python on the same JSON. `pytest tests/harness/test_count_triple.py tests/harness/test_agree_polyglot.py`. Hash-level DETECTED is `compare_counter_reports` after `nist_out.counter_report`.

**Virtual shuffle copies:** `virtual_shuffle.py` plus C++ / Go / Rust CLIs under `services/counting/shuffle/`. Same `zte-count:{seed}:{i}` Fisher–Yates. `pytest tests/harness/test_virtual_shuffle.py tests/harness/test_shuffle_polyglot.py`.

**HTTP:** Python `services/counting/app.py` is the original prototype and pytest host. Load-bearing CQRS is Go and Rust (`services/counting/http-go/` `zte-counting-go`, `http-rust/` `zte-counting-rust`). Same commands and queries: `POST /commands/RecordCounterReport` then `GET /queries/CounterAgreement?id=`. Third report decides. Disagreement is 409, not a merged winner. Agreed occupancy is `OccupancyDriver` (`MemoryOccupancy` in-process; `HttpOccupancyDriver` for audit). `GET /queries/OccupancyWires?id=` includes `wires_sha256` (canonical JSON of wires sorted by `ballot_id`). Match publishes `ZTE.CounterAgreement` with `occupancy_sha256` and `ZTE.OccupancyWires` on the bulletin. The two digests match. Split publishes `ZTE.CounterDisagreement` and no wires. That split is `ZTE.UncountableSheet` `counter_disagreement` (query `UncountableSheets`); scanners already succeeded. `GET /queries/CounterDisagreement?id=` reads the detection. RLA must not take a clerk `cvr_wire`. Live wires that no longer match `occupancy_sha256` publish `ZTE.OccupancyTamper`; `GET /queries/OccupancyTamper?id=` reads it. `GET /queries/VirtualShuffle?id=` reads the attested permutation. `POST /commands/TriggerMulligan` is a recorded decision; software does not auto-void. Occupied write-in ovals crop to PNG for humans (`CropOccupiedWriteIns` / `RecordWriteInMarks`); two people must agree, no silent majority. ObservabilityDriver default Null. JSON only. `pytest tests/harness/test_counting_http.py tests/harness/test_counting_http_go.py tests/harness/test_rla_sample.py`.
