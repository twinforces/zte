# Oracle

**Why:** Eligibility, aliveness, and test ballots must not be solely office-controlled or the tests are self-graded. The port is `OracleDriver`. The default implementation is a stub that denies.

**How:** `eligibility` / `alive` return VRI-shaped records without ballot fields. `commit_test_ballot` stores a `ZTE.WireBallot` intent. `reveal_test_ballot` fails until image commitment. `NoteImageCommitment` calls `note_printed`. Null default. Memory for pytest. Observed meters are `method.OracleDriver`. Registration `GET /queries/Eligibility` and `GET /queries/Aliveness` are official-only. `CommitTestBallot` / `RevealTestBallot` are seat commands. Voter ids, commit ids, and mark bits are not tags. This port does not print canary slips.
