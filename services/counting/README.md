# Counting service

**Why:** Hosts agreement/disagreement over three CounterDriver implementations. Does not itself interpret marks. A silent average would hide a cheating stack.

Occupancy slice: `agree.compare_occupancy` compares `ZTE.WireBallot` mark bits from C++, Go, and Rust. Same bits → `ZTE.CounterAgreement` status `agreed`. Any flip → `ZTE.CounterDisagreement` (DETECTED). No merged winner.

NIST slice: `nist_out.counter_report` maps occupancy bits to `CVR.CastVoteRecordReport` and an ERR-shaped `ElectionResults.ElectionReport`, then SHA-256 of canonical JSON. `GeneratedDate` is an input so hashes are stable. Ordinary CVRs have sheet `U`, not voter ids. Matching hashes agree; a flipped box is DETECTED. Vote-for-1 lives in each counter binary (`vote_for` on geometry), not here. Binaries live under [../counters/](../counters/README.md).

Virtual shuffle: `virtual_shuffle.permute_committed` before each counter. Attested seed per stack. Not the collator. Not the lab hopper.

Write-ins: `writein.crop_occupied_writeins` from the camera PNG. Humans mark a pre-registered list. No optical character recognition.

Harness: `pytest tests/harness/test_count_triple.py tests/harness/test_nist_cvr.py tests/harness/test_virtual_shuffle.py tests/harness/test_writein_humans.py`.
