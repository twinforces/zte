# OracleDriver

## Why

Eligibility, aliveness, canaries, and test ballots must not be solely office-controlled or the tests are self-graded.

## Contract

- Eligibility/aliveness lookups: VRI-shaped records, no ballot content.
- `issue_canary` -> `ZTE.CanaryIssuance`. Rate **1 * party * hour per precinct**. Red-team twin floods this.
- `commit_test_ballot` -> `ZTE.TestBallotCommit` of a `ZTE.WireBallot` intent before print.
- `reveal_test_ballot` -> `ZTE.TestBallotReveal` only after image commitment exists.

Red-team twin: early reveal, canary floods, eligibility flips without attribution.
