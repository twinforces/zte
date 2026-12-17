# Audit and operations

**Why:** Dashboard queries, RLA sampler/expander, mulligan hooks, observer intake.

Observer slice: `POST /commands/SubmitObserverReport`. Dual-party captains each file their own report. Full `text` is permissioned. Bulletin `ZTE.ObserverReportIndex` is precinct/party counts only. `GET /queries/ObserverReportIndex` returns those counts, never the narrative. A report is evidence, not a veto and not a mulligan.

RLA slice: `DrawRLASample` / `GET /queries/RLASample`. Public seed. `alpha` is a governance knob (tests may use 0.05; it is not compiled). Comparison `n = ceil(ln(alpha)/ln(1-m))`. A claimed order that does not match the seed is 409 `biased_sample`, publishes `ZTE.RLASampleBias`, and is readable at `GET /queries/RLASampleBias`. `ExpandRLASample` takes the next ids from the same permutation. `RecordRLAComparison` is two humans vs `OccupancyDriver` (memory in tests; `HttpOccupancyDriver` against counting `OccupancyWires` when `ZTE_COUNTING_URL` is set). A clerk `cvr_wire` is 400. Paper split or CVR mismatch is DETECTED and published (`ZTE.RLAPaperDisagreement` / `ZTE.RLADiscrepancy`). `GET /queries/RLADiscrepancy` reads paper≠CVR. `GET /queries/RLAPaperDisagreement` reads split paper readers. Occupancy digest mismatch publishes `ZTE.OccupancyTamper` and is readable at `GET /queries/OccupancyTamper`. Software does not auto-expand or mulligan.

Load-bearing CQRS HTTP is Go and Rust (`services/audit/http-go/`, `http-rust/`). Python FastAPI (`app.py`) is the original prototype and pytest host (occupancy-tamper mutation). `pytest tests/harness/test_observer_report.py tests/harness/test_rla_sample.py tests/harness/test_audit_http_native.py`.
