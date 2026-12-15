# 09 — Counting

## Why

One counter is a vendor. Three counters that disagree are a detection. Agreement is not "the office picked a winner."

## Triple `CounterDriver`

Each implementation consumes published images (canonical ordinary, full canary/test) and must also pass the **generated PNG suite** for every `ZTE.WireBallot` variant of each style. Output:

- NIST [`CVR.CastVoteRecordReport`](https://doi.org/10.6028/NIST.SP.1500-103)
- [ERR](https://doi.org/10.6028/NIST.SP.1500-100r2)-shaped contest aggregates
- Hash of the per-ballot interpretation log

Independent stacks: **C++**, **Go**, **Rust**. Shared C++ LCD is allowed for [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of files and selection-region geometry only. Mark classification must not live in a shared library. The public validation suite is the ballot-subsystem image set keyed by wire ballot. Public ordinary input is the **canonical** image; auditors may rerun against originals when checking a substitution.

Before each counter runs, a **virtual shuffler** permutes the committed set so scan order is not a side channel. Physical hoppers stay in the precinct. [26-shufflers.md](26-shufflers.md).

## Agreement handler

Compares contest totals and, where required, CVR-level interpretation. Agreement -> dashboard shows a single public aggregate with three attestations. Disagreement -> `ZTE.CounterDisagreement` (detection). RLA expansion is an audit command. Mulligan is government. No silent average.
