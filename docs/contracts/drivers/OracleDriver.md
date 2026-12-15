# OracleDriver

## Why

Eligibility, aliveness, canaries, and test ballots must not be solely office-controlled or the tests are self-graded.

## Contract

- Eligibility/aliveness lookups: VRI-shaped records, no ballot content.
- Canary **envelope** is physical; staff record `ZTE.CanaryClaim` on `LedgerDriver`. This port does not print extra slips.
- `reveal_canary` only after image commitment.
- Test-ballot oracles stay on this port. Do not mix them with walk-up canaries.
- `commit_test_ballot` -> `ZTE.TestBallotCommit` of a `ZTE.WireBallot` intent before print.
- `reveal_test_ballot` -> `ZTE.TestBallotReveal` only after image commitment exists.

Red-team twin: early reveal, envelope stuffing, eligibility flips without attribution.
