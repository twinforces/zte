# 21 — Governance knobs (not compiled constants)

## Why

Risk limits, how long a withholder can stall, and how dark a bubble counts as a vote are **political and empirical**. Software exposes them as endorsed election parameters on the ledger. Changing a knob is a 3-of-5 fact, visible on the bulletin board. Implementers do not pick a number in a header file.

Python harness examples (`alpha` 0.05) are **not** production values. Production numbers are **election-operator control** and must be **public**. The harness may copy whatever the operator published; it must not be the only place the number exists.

## RLA risk limit

Ballot-comparison RLA (paper vs committed images / wire ballots). The risk limit `alpha` is settable per election (or per contest if governance wants that). Default can be a documented example (for tests: `0.05`) but production values are governance. Stratification (by precinct, by batch) is also a parameter list, not architecture. Live draw: `DrawRLASample` takes `alpha` on the command body. `rla.py` does not compile `0.05`.

## Endorsement SLA

`pending_sla_seconds` on `ZTE.EndorsementPolicy` is the same class of knob. Architecture only says: there is a clock, silence is withholding, outcomes are status-quo / expand-N / freeze. How many seconds is 3-of-5's problem.

## Mark fill threshold (start at 10%)

Each selection region gets a fill fraction in `[0, 1]` (inked pixels over region area, or equivalent). `mark_fill_threshold` is a knob.

- **Start at `0.10`.** Nearly any ink in the box is a vote. That is voter-intent generous: a check, an X, a weak pencil still counts. 50% would throw away those. Real ballots will tell us if 10% is too noisy (dust, bleed). Until then, keep it a knob and default low.
- Below threshold -> `no_mark`.
- Vote-for-N contests: every box at or above threshold is `mark`. Too many marks is an overvote on that contest (wire ballot still records the bits; counters apply contest rules).
- **Vote-for-1 (single office):** among boxes in that contest, the **most filled** box that meets the threshold is the vote (`mark`); the others are `no_mark` on the wire ballot. Intent: a stray 12% slash should not overvote a 90% oval.
- **Tie epsilon is half the fill threshold.** `mark_fill_tie_epsilon = 0.5 * mark_fill_threshold`. With the starting 10% threshold, epsilon is **5% of region fill**. If the top two fills differ by less than that, do not silently pick. Record an overvote-class interpretation (or dual-scan disagreement if the two cameras order them differently). Changing the threshold automatically changes epsilon. Do not compile a separate `0.02`.

Dual-scan still compares the resulting `ZTE.WireBallot`, not the raw percentages. Threshold and argmax run independently on each scan, then the bits must match.

Publish the knob values with the ballot definition so counters and the public validation suite use the same numbers.

## Join throttle (start at 8 per hour)

`join_throttle_per_hour` caps **HTTP** `GET /queries/VoterSheetJoin` per enrolled actor on the capture working set. Start at **8**. Over is 429 and `ZTE.JoinThrottleEvent`. This is console detection, **not** a Fabric/chaincode quota (a ledger cannot enforce a read throttle). The real bound is that `IssuedSheet` does not name a voter. Mail envelopes remain a receipt. See [22-identity.md](22-identity.md).

## Canary two-part id

Canary pages are keyed by `checksum_id = SHA-256(C || U)`. That is not a knob. Envelope size still is. See [22-identity.md](22-identity.md), [23-canary-oracle.md](23-canary-oracle.md), [27-government-decisions.md](27-government-decisions.md).
