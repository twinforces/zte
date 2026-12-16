# OracleDriver

## Why

Eligibility, aliveness, canaries, and test ballots must not be solely office-controlled or the tests are self-graded.

## Contract

- Eligibility/aliveness lookups: VRI-shaped records, no ballot content.
- Canary **envelope** is physical; staff record `ZTE.CanaryClaim` on `LedgerDriver`. This port does not print extra slips.
- `reveal_canary` only after image commitment.
- Test-ballot oracles stay on this port. Do not mix them with walk-up canaries.
- `commit_test_ballot` -> `ZTE.TestBallotCommit` of a `ZTE.WireBallot` intent before print.
- `reveal_test_ballot` -> `ZTE.TestBallotReveal` only after `note_image_commitment`.

**Default:** `NullOracleDriver` (denies, early-reveal on test ballots). Pytest uses `MemoryOracleDriver`. Registration `create_app` installs the wrap. `GET /queries/Eligibility?id=` is official-only and returns that VRI-shaped body.

Meters wrap the port as `eligibility.OracleDriver` / `alive.OracleDriver` / `commit_test_ballot.OracleDriver` / `note_image_commitment.OracleDriver` / `reveal_test_ballot.OracleDriver` (`ObservedOracleDriver`). Failures also `count({method}.OracleDriver.error)`. Voter ids, commit ids, and mark bits are not tags.

Red-team twin: early reveal, envelope stuffing, eligibility flips without attribution.
