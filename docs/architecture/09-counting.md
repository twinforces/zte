# 09 — Counting

## Why

One counter is a vendor. Three counters that disagree are a detection. Agreement is not "the office picked a winner."

**Interim milestone:** once the system can **generate official paper ballots**, hand counting is a complete election path. Paper is already ground truth. Scan, scrub, and the C++/Go/Rust triple are accelerators and detection, not a prerequisite for a canvass. Write-ins at that table are humans reading the crop, not software.

## Triple `CounterDriver`

Each implementation consumes published images (canonical ordinary, full canary/test) and must also pass the **generated PNG suite** for every `ZTE.WireBallot` variant of each style. Output:

- NIST [`CVR.CastVoteRecordReport`](https://doi.org/10.6028/NIST.SP.1500-103)
- [ERR](https://doi.org/10.6028/NIST.SP.1500-100r2)-shaped contest aggregates
- Hash of the per-ballot interpretation log

Independent stacks: **C++**, **Go**, **Rust**. Shared C++ LCD is allowed for [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of files and selection-region geometry only. Mark classification must not live in a shared library. The public validation suite is the ballot-subsystem image set keyed by wire ballot. Public ordinary input is the **canonical** image; auditors may rerun against originals when checking a substitution.

**First copy (C++ occupancy):** `services/counters/cpp/zte-counter-cpp` reads a fixture PNG plus published selection rectangles and emits `ZTE.WireBallot` occupancy bits. Fill is the dark fraction of the **inner half** of the oval (luma < 128), compared to the public `mark_fill_threshold` knob. That is not `wire_read.region_fill` (empty-style subtract). Overvotes stay as bits on this slice. Go, Rust, vote-for-1 argmax, and NIST CVR/ERR wait. `pytest tests/harness/test_cpp_counter.py`.

Before each counter runs, a **virtual shuffler** permutes the committed set so scan order is not a side channel. Physical hoppers stay in the precinct. [26-shufflers.md](26-shufflers.md).

## Write-ins (deferred)

Layout already emits a write-in **oval** (occupancy on `ZTE.WireBallot`) and a `ZTE.WriteInBox` crop. Public ordinary images stay filled/empty bubbles; the handwriting is **not** on the public wire ballot. [19-wire-ballot.md](19-wire-ballot.md).

ZTE will **not** solve reading people’s handwriting. Most elections write-ins are irrelevant and can stay occupancy-only. When a jurisdiction insists on a pre-registered write-in list, counting will:

1. Catch occupied write-in ovals.
2. Present the `WriteInBox` image from those ballots.
3. Collect multiple people in parallel marking against the pre-registered list (and a residual “not on list”).

That path is tedious, human, and a **later counting slice**. Do not put optical character recognition in a counter.

Counters tally **successful votes** (counted commitments). VOID / spoiled / provisional-held sheets are not in that total; they stay on the close logs in [29](29-ballot-reconciliation.md).

## Agreement handler

Compares contest totals and, where required, CVR-level interpretation. Agreement -> dashboard shows a single public aggregate with three attestations. Disagreement -> `ZTE.CounterDisagreement` (detection). RLA expansion is an audit command. Mulligan is government. No silent average.
