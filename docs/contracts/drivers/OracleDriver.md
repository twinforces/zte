# OracleDriver

## Why

Eligibility, aliveness, canaries, and test ballots must not be solely office-controlled or the tests are self-graded.

## Contract

- Eligibility/aliveness lookups: VRI-shaped records, no ballot content.
- Canary coupons live on `LedgerDriver` (public). This port does not mint inventory.
- `redeem_canary_coupon`: party hardware key **or** Patriot chaincode auto-sign on check-in plus prior intent. -> `ZTE.CanaryIssuance` **commit** (no page-id yet).
- `reveal_canary` only after image commitment.
- `commit_test_ballot` -> `ZTE.TestBallotCommit` of a `ZTE.WireBallot` intent before print.
- `reveal_test_ballot` -> `ZTE.TestBallotReveal` only after image commitment exists.

Red-team twin: early reveal, coupon floods, mint without 3-of-5, gov veto on redeem, eligibility flips without attribution.
