# OracleDriver

## Why

Eligibility, aliveness, canaries, and test ballots must not be solely office-controlled or the tests are self-graded.

## Contract

- Eligibility/aliveness lookups: VRI-shaped records, no ballot content.
- `issue_canary` -> `ZTE.CanaryIssuance` (rate-limited page-id).
- `commit_test_ballot` -> `ZTE.TestBallotCommit` before print.
- `reveal_test_ballot` -> `ZTE.TestBallotReveal` only after image commitment exists.

Red-team twin: early reveal, canary floods, eligibility flips without attribution.
