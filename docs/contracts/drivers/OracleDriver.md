# OracleDriver

## Why

Eligibility, aliveness, canaries, and test ballots must not be solely office-controlled or the tests are self-graded.

## Contract

- Eligibility/aliveness lookups: VRI-shaped records, no ballot content. Handlers may pass the stored voter document as `record=` so a driver can apply a rule without stuffing names into the response.
- Demo drivers (`ZTE_ORACLE=demo`): villain middle name → felon; residence `colocator` `PO:` → not a residence. `ConjunctionOracle` denies if either fires. Not SSA/SAVE.
- Canary **envelope** is physical; staff record `ZTE.CanaryClaim` on `LedgerDriver`. This port does not print extra slips.
- `reveal_canary` only after image commitment.
- Test-ballot oracles stay on this port. Do not mix them with walk-up canaries.
- `commit_test_ballot` -> `ZTE.TestBallotCommit` of a `ZTE.WireBallot` intent before print.
- `note_printed(printed_code)` — same hop as canary `NoteImageCommitment`. Unknown `U` is a no-op.
- `reveal_test_ballot` -> `ZTE.TestBallotReveal` only after image commitment exists.

**Default:** `NullOracleDriver` (denies, early-reveal on test ballots). Pytest uses `MemoryOracleDriver`. Registration `create_app` installs the wrap. `GET /queries/Eligibility?id=` and `GET /queries/Aliveness?id=` are official-only and return VRI-shaped bodies. `CommitTestBallot` / `RevealTestBallot` are enrolled-seat commands. Ledger facts name the commit id, not the mark bits. `NoteImageCommitment` also `note_printed` so reveal waits on the same pair as canaries.

Meters wrap the port as `eligibility.OracleDriver` / `alive.OracleDriver` / `commit_test_ballot.OracleDriver` / `note_image_commitment.OracleDriver` / `reveal_test_ballot.OracleDriver` (`ObservedOracleDriver`). Failures also `count({method}.OracleDriver.error)`. Voter ids, commit ids, and mark bits are not tags.

Red-team twin: early reveal, envelope stuffing, eligibility flips without attribution.
