# Counting service

**Why:** Hosts agreement/disagreement over three CounterDriver implementations. Does not itself interpret marks. A silent average would hide a cheating stack.

Occupancy slice: `agree.compare_occupancy` compares `ZTE.WireBallot` mark bits from C++, Go, and Rust. Same bits → `ZTE.CounterAgreement` status `agreed`. Any flip → `ZTE.CounterDisagreement` (DETECTED). No merged winner. Agreement itself also has C++ / Go / Rust CLIs (`agree/`) that must match Python.

NIST slice: `nist_out.counter_report` maps occupancy bits to `CVR.CastVoteRecordReport` and an ERR-shaped `ElectionResults.ElectionReport`, then SHA-256 of canonical JSON. `GeneratedDate` is an input so hashes are stable. Ordinary CVRs have sheet `U`, not voter ids. Matching hashes agree; a flipped box is DETECTED. Vote-for-1 lives in each counter binary (`vote_for` on geometry), not here. Binaries live under [../counters/](../counters/README.md).

Virtual shuffle: `virtual_shuffle.permute_committed` before each counter. Attested seed per stack. Not the collator. Not the lab hopper. C++ / Go / Rust CLIs (`shuffle/`) must emit the same order and hash.

Write-ins: `writein.crop_occupied_writeins` from the camera PNG. Humans mark a pre-registered list. No optical character recognition. HTTP: `CropOccupiedWriteIns` then `RecordWriteInMarks`. Agreed choice is `GET /queries/WriteInMarks`. Split marks → 409 `ZTE.WriteInDisagreement`, readable at `GET /queries/WriteInDisagreement`. Crop PNG is permissioned `GET /writein-crops/{id}`, not the bulletin.

HTTP: `app.py` is FastAPI like capture. `POST /commands/RecordCounterReport` stores occupancy wires and/or NIST hashes. The third distinct counter runs `compare_occupancy` / `compare_counter_reports`. Match → `GET /queries/CounterAgreement` status `agreed` and `MemoryOccupancy.put_agreed`. `GET /queries/OccupancyWires` is the RLA read model (`OccupancyDriver`). Audit live: `HttpOccupancyDriver` / `ZTE_COUNTING_URL`. Match also publishes `ZTE.CounterAgreement` and `ZTE.OccupancyWires` on BulletinBoardDriver. Mismatch → 409 `ZTE.CounterDisagreement` on the bulletin, no occupancy to audit, readable at `GET /queries/CounterDisagreement`. A swapped occupancy map after agreement is 409 `occupancy_tamper`, publishes `ZTE.OccupancyTamper`, and is readable at `GET /queries/OccupancyTamper`. `POST /commands/RecordVirtualShuffle` attests a per-counter permutation (`zte-count:` seed). `POST /commands/TriggerMulligan` records a government decision; it does not void the contest. ObservabilityDriver default Null. No XML.

Harness: `pytest tests/harness/test_count_triple.py tests/harness/test_agree_polyglot.py tests/harness/test_nist_cvr.py tests/harness/test_virtual_shuffle.py tests/harness/test_shuffle_polyglot.py tests/harness/test_writein_humans.py tests/harness/test_writein_http.py tests/harness/test_counting_http.py`.
