# Python test harness

**Why:** Models, ViewModels, CQRS contract tests, end-to-end, and Jepsen-style LedgerDriver tests should share one language. Playwright bindings are allowed. This harness is not bound to the triple-counter language rule.

- `test_registration_http.py` — CQRS happy path.
- `test_registration_attacks.py` — toxic-office DETECTED / patched rows (hard-delete, skip 3-of-5, freeze, ACK leak, last-name cohort).
- `test_personal_status_vm.py` — ACK ViewModel refuses PII.
- `test_fabric_ledger.py` — Fabric 2.5.16 pin and no `hard_delete` method (mock gateway).

Run `pytest` from the repo root (`pyproject.toml` sets `pythonpath`).

Kitchen platen scans: `tests/harness/kitchen/` (`ten_ballot.py ingest`). Empty until the 12-sheet Epson run. Replay test skips when `count` is 0. Not the occupancy suite.
