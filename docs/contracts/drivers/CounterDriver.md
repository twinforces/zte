# CounterDriver

## Why

Three independent interpretations of the same public images. One vendor binary is not a count.

## Contract

- Input: `image_set_id` (published PNGs + commitments).
- Output: `ZTE.CounterReport` plus stored NIST `CVR.CastVoteRecordReport` and ERR-shaped contest results (hashed in the report).
- Three implementations, same port, different codebases.

**Forbidden:** reading the permissioned roll to "help" interpret ordinary ballots; linking voter ids to ordinary CVRs.

**Occupancy slice:** PNG + geometry JSON in; `ZTE.WireBallot` marks out. C++, Go, and Rust binaries. Full CVR/ERR/log-hash report waits. Classification stays inside each binary, not a shared LCD.
