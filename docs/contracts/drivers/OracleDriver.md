# OracleDriver

## Why

Eligibility, aliveness, and canaries must not be solely office-controlled or the tests are self-graded. Identified test ballots are retired.

## Contract

- Eligibility/aliveness lookups: VRI-shaped records, no ballot content. Handlers may pass the stored voter document as `record=` so a driver can apply a rule without stuffing names into the response.
- Demo drivers (`ZTE_ORACLE=demo`): villain middle name → felon; residence `colocator` `PO:` → not a residence. `ConjunctionOracle` denies if either fires. Not SSA/SAVE.
- Canary **envelope** is physical; staff record `ZTE.CanaryClaim` on `LedgerDriver`. This port does not print extra slips.
- `reveal_canary` only after image commitment.
- `note_printed(printed_code)` — same hop as canary `NoteImageCommitment`. Unknown `U` is a no-op. HTTP `CommitTestBallot` / `RevealTestBallot` return 410.

**Default:** `NullOracleDriver` (denies). Pytest uses `MemoryOracleDriver`. Registration `create_app` installs the wrap. `GET /queries/Eligibility?id=` and `GET /queries/Aliveness?id=` are official-only and return VRI-shaped bodies. `NoteImageCommitment` also `note_printed` so canary reveal waits on the camera pair.

Meters wrap the port as `eligibility.OracleDriver` / `alive.OracleDriver` / `note_image_commitment.OracleDriver` (`ObservedOracleDriver`). Failures also `count({method}.OracleDriver.error)`. Voter ids are not tags.

Red-team twin: early reveal, envelope stuffing, eligibility flips without attribution.
