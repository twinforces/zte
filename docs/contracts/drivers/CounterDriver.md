# CounterDriver

## Why

Three independent interpretations of the same public images. One vendor binary is not a count.

## Contract

- Input: `image_set_id` (published PNGs + commitments).
- Output: `ZTE.CounterReport` plus stored NIST `CVR.CastVoteRecordReport` and ERR-shaped contest results (hashed in the report).
- Three implementations, same port, different codebases.

**Forbidden:** reading the permissioned roll to "help" interpret ordinary ballots; linking voter ids to ordinary CVRs.

**Occupancy slice:** PNG + geometry JSON in; `ZTE.WireBallot` marks out. C++, Go, and Rust binaries. Classification stays inside each binary, not Boring Image Rectangles. That library does not decode JPEG.

**NIST slice:** occupancy bits → `CVR.CastVoteRecordReport` + ERR-shaped contest totals → SHA-256 in `ZTE.CounterReport`. Frozen timestamp. No voter ids.

**Vote-for-1:** each binary applies most-filled when geometry has `vote_for`. Tie epsilon is half the fill threshold. Occupancy suite omits `vote_for`.
