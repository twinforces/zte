# Counting service

**Why:** Hosts agreement/disagreement over three CounterDriver implementations. Does not itself interpret marks. A silent average would hide a cheating stack.

Occupancy slice: `agree.compare_occupancy` compares `ZTE.WireBallot` mark bits from C++, Go, and Rust. Same bits → `ZTE.CounterAgreement` status `agreed`. Any flip → `ZTE.CounterDisagreement` (DETECTED). No merged winner.

NIST CVR/ERR hashes and vote-for-1 argmax wait. Binaries live under [../counters/](../counters/README.md).

Harness: `pytest tests/harness/test_count_triple.py`.
