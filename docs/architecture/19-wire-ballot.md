# 19 — Wire ballot (mark / no-mark) and dual-scan

## Why

Pixels lie and cameras disagree on dust. On **election day**, **vote boxes** are the election. Two live scans agree when they produce the same `ZTE.WireBallot`: ballot style / sheet id plus a mark/no-mark bit per selection region. Broad agreement, not pixel identity.

**Qualification** (lab / test ballots) is stricter and closer to the gist: locate registration marks precisely; agree on known test sheets; published **black/white thresholds**. A tight pixel grid (even a 4-pixel fuzz, as in an old PDF-to-HTML pass) is a **stretch goal** for that suite only. Pixel agreement is not sufficient: that pass still missed turning every `f` into the `fl` ligature. Qualification must catch semantic misses on test ballots, not only aligned pixels.

This `WireBallot` language is also the counter test suite. The ballot subsystem can **draw a PNG for every wire-ballot variant** so independent counters prove they read boxes the same way.

## Wire type

`ZTE.WireBallot`:

- `ballot_id` (style + sheet identity printed in registration marks)
- `marks[]`: `{ option_id, state }` where `state` is `mark` or `no_mark`

No contest totals. No voter id on ordinary ballots. Canary/test wrappers may add `ZTE.OracleLink` after reveal.

Dual-scan path: each scanner PNG -> fill fraction per box -> apply **knobs** (default 10% threshold; vote-for-1 uses most-filled box) -> `WireBallot`. Agreement compares the two wire ballots, not the percentages. Equal -> commit both PNG SHA-256s plus the agreed wire ballot. Unequal -> EEL, no commit. See [21-governance-knobs.md](21-governance-knobs.md).

SHA-256 still names the **files**. Agreement names the **marks**.

## Canonical images

The same wire ballot is what the cleaner renders: filled bubbles for `mark`, empty for `no_mark`, nothing else. That PNG is the public ordinary image. Original camera PNG stays permissioned.

## Exhaustive image suite

For each ballot style, the designer knows the selection regions. The subsystem enumerates mark/no-mark assignments (legal under contest rules **and** illegal over/under-votes as expected-fail fixtures) and emits:

- `ZTE.WireBallot`
- canonical PNG
- SHA-256 of that PNG

Counters must match the wire ballot for every fixture. If a style has too many boxes for a naive `2^n` in one job, shard by contest; do not skip a region. Write-in regions are boxes too (`mark` means "write-in occupied"; the text itself is not on the public wire ballot).
