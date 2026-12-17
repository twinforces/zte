# Load

**Why:** Election-day heat is capture (door + scan/commit), counting (three occupancy reports per set), and registration reads. Audit and RLA are small. Python pytest is correctness; a Python cannon saturates itself and lies about Go/Rust capacity.

**How:** One Go binary `zte-load`. Scenarios: `counting`, `capture-door`, `capture-scan`, `registration-read`. Prints JSON `{requests, errors, error_rate, p95_ns, rps}`. Ids stay off the series. `pytest tests/harness/test_load_go.py`.
