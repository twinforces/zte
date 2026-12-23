# Python test harness

**Why:** Models, ViewModels, CQRS contract tests, end-to-end, and Jepsen-style LedgerDriver tests should share one language. Playwright bindings are allowed. This harness is not bound to the triple-counter language rule.

- `test_registration_http.py` — CQRS happy path.
- `test_election_graph.py` — `SubmitElectionDefinition` preflights a forest and appends all facts or none.
- `test_registration_http_native.py` — Go / Rust voter-list HTTP (3-of-5, freeze, ACK). Graph Submit is all-or-none.
- `test_capture_http_native.py` — Go / Rust scanning HTTP (PNG hopper, door logs).
- `test_registration_attacks.py` — toxic-office DETECTED / patched rows (hard-delete, skip 3-of-5, freeze, ACK leak, last-name cohort).
- `test_personal_status_vm.py` — ACK ViewModel refuses PII.
- `test_fabric_ledger.py` — Fabric 2.5.16 pin and no `hard_delete` method (mock gateway).
- `test_lane_county_proof.py` / `test_lane_county_designer.py` — Lane County Nov 3 2026 E-019 proof catalog; Dunes City / Oakridge / Westfir styles via DefineContest.
- `test_comic_voters.py` / `test_demo_oracles.py` — First Hero|Villain Last roll; felon and PO-box oracles; IRS 990 Lane fixture.

Run `pytest` from the repo root (`pyproject.toml` sets `pythonpath`).

Kitchen platen scans: `tests/harness/kitchen/` (`ten_ballot.py ingest`). Replay is `test_kitchen_scans_replay_as_camera_evidence`. Not the occupancy suite.

C++ occupancy counter: `test_cpp_counter.py` builds `zte-counter-cpp` (`clang++` or `g++` + zlib, cmake optional) and checks mayor `fixture_suite` bits.

Go occupancy counter: `test_go_counter.py` builds `zte-counter-go` (`go build`, stdlib `image/png`) against the same suite.

Rust occupancy counter: `test_rust_counter.py` builds `zte-counter-rust` (`cargo build --release`) against the same suite.

Count-triple occupancy: `test_count_triple.py` — three matching reports agree; a flipped third is DETECTED; live C++/Go/Rust on the mayor suite.

NIST CVR/ERR hashes: `test_nist_cvr.py` — occupancy bits to CastVoteRecordReport + ERR-shaped totals; flipped hashes DETECTED.

Vote-for-1: `test_vote_for_one.py` — equal full ovals stay overvote bits; a 25% stray loses to a full oval. Each binary applies the knob on its own fill.

Virtual shuffle: `test_virtual_shuffle.py` — per-counter seed, not lab hopper, NIST hashes still agree. Polyglot order: `test_agree_polyglot.py` / `test_shuffle_polyglot.py`.

Virtual Lane election: `test_virtual_election.py` — styles, occupancy-only Go/Rust. Plumbing (default CLI): `test_virtual_plumbing.py` — RegisterVoter, check-in, dual-commit, C++/Go/Rust on counting HTTP, DuckDB. CLI appends to the native Fabric peer when `:7474` is up. `python3 scripts/virtual_election.py` (`--occupancy-only`, `--no-fabric`). Gallery stills: `--demo-shots`. Platen: `test_scan_issues.py`.

Go counting HTTP: `test_counting_http_go.py` — load-bearing CQRS (`zte-counting-go`). Occupancy hash and shuffle match Python. No XML. No hard-delete.

Write-in humans: `test_writein_humans.py` / `test_writein_http.py` / `test_writein_cure.py` — occupied oval crops `WriteInBox`; two people; typed-name cure with autocomplete; disagreement DETECTED; no OCR. CQRS `CropOccupiedWriteIns` / `RecordWriteInMarks` / `RecordWriteInCure`. Dual-scan disagreement PNGs: `test_scan_disagreement_images.py`, `hand_marks.py`.

RLA sample: `test_rla_sample.py` — public seed, alpha knob, biased claimed order DETECTED, expand continues the permutation, two humans vs CVR, mismatch DETECTED without auto-expand.
