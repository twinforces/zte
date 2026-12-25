# Oracle

**Why:** Eligibility, aliveness, and canaries must not be solely office-controlled or the tests are self-graded. The port is `OracleDriver`. The default implementation is a stub that denies. Identified test ballots are retired.

**How:** `eligibility` / `alive` return VRI-shaped records without ballot fields. `NoteImageCommitment` calls `note_printed`. Null default. Memory for pytest. `ZTE_ORACLE=demo` installs villain-felon plus PO-box residence oracles (`demo_oracles.py`). Observed meters are `method.OracleDriver`. Registration `GET /queries/Eligibility` and `GET /queries/Aliveness` are official-only. HTTP `CommitTestBallot` / `RevealTestBallot` are 410. Voter ids are not tags. This port does not print canary slips.
