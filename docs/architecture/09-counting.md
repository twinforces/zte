# 09 — Counting

## Why

One counter is a vendor. Three counters that disagree are a detection. Agreement is not "the office picked a winner."

## Triple `CounterDriver`

Each implementation consumes a published image set id and produces:

- NIST `CVR.CastVoteRecordReport`
- ERR-shaped contest aggregates
- Hash of the per-ballot interpretation log

Codebases must be independent (different authors and stacks). The public validation suite reruns fixtures against all three.

## Agreement handler

Compares contest totals and, where required, CVR-level interpretation. Agreement -> dashboard shows a single public aggregate with three attestations. Disagreement -> `ZTE.CounterDisagreement`, RLA expansion and/or mulligan hooks. No silent average.
