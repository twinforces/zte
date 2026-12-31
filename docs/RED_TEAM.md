# Red-team attack catalog (known attacks)

## Why

Crowd-sourced and academic scenarios already run against this design. CLI / Ringmaster sessions **treat these as known**. Do not re-analyze them as novel unless the user asks to re-run a card. Prefer new attacks, combinations, or residuals that still fail.

This is **not** a per-service fault-injection product. Test fakes may still inject partitions. The catalog is the attack *ideas* and their last verdict.

Portable copy lives in the public gist (DESIGN BASELINE). Architecture notes still win on contracts.

## How to use in a session

1. Read this file (or the gist "Already run" section).
2. If the user names a row below, cite the stored result; do not invent a new verdict.
3. Offer **new** scenarios. Do not treat lookalike-emoji or sole-office custody as open software bugs. Those are blocked **in real life** by the election operator and by custody law (see below).
4. New verdicts that stick get a new row here (and in the gist) on the next hygiene pass.

Outcome labels match the gist: **FAILURE** (no independent signal), **DETECTED** (effect but a signal remains), **DESIGN HELD** (impractical under stated assumptions). Some rows were **FAILURE then patched** in the baseline.

## Crowd-sourced / explicitly run

| Name | Result | Core idea |
|---|---|---|
| Silent mass soft-delete of last-name cohort | DETECTED / residual | Bulk `valid=false` on a demographic slice, timed to look routine |
| Extra ballots inserted after check-in | DETECTED | Paper or electronic ballots added post-check-in |
| After-the-fact in-person outing via voter→U plus U→scan | DETECTED (console) / **FAILURE if on chain** | Mail is an unfixable receipt. Door `U` is random. Do not write the join to Fabric (`join_on_ledger`). HTTP `VoterSheetJoin` trips `ZTE.JoinThrottleEvent`. Pad/disk copies remain IRL custody. A ledger cannot throttle reads. |
| Toxic precinct captain false checklist | DETECTED | Captain reports wrong turnout or wrong marks. `CheckPhaseItem` names the actor; a tick is not proof. |
| Biased RLA sample | DETECTED | Sample drawn or interpreted to favor one side; `ZTE.RLASampleBias` publishes and `GET RLASampleBias` reads it |
| Clerk-supplied RLA CVR wire | DETECTED | Comparison body cannot replace CounterAgreement occupancy |
| Rewritten OccupancyWires with stale digest | DETECTED | HttpOccupancyDriver rejects wires_sha256 mismatch; `ZTE.OccupancyTamper` publishes and `GET OccupancyTamper` reads it |
| World-state poke with no command | DETECTED | `zte-ledger-audit` `uncommanded` / mismatch; tattle max 0 |
| Stolen PIV keeps writing | DETECTED | `RevokeHardwareKey`; that `key_id` is 401; last seat key still revokes |
| Ghost / deceased voters left active | DETECTED | Tom Sawyer problem: dead-but-active records |
| Selective scanner under-count | DETECTED | Scanner drops or under-counts one candidate |
| One of three counters flips occupancy | DETECTED | A single `WireBallot` disagrees; no silent average |
| One of three counters diverges CVR/ERR hashes | DETECTED | Occupancy mapper SHA-256 triples disagree; no hash mix |
| Parallel humans disagree on a write-in crop | DETECTED | No silent majority; residual `not_on_list` is a listed choice |
| Single corrupt official bulk ledger write | DETECTED | One identity tries multi-party write |
| Single operator controls paper custody | **FAILURE (IRL)** | Dystopia: same office produces, issues, and holds paper. Blocked by real-world dual-control / observers / seals, not by a software patch. If those IRL controls are also defeated, no technical design can save the election. |
| Lookalike emoji shirt (Fake Dan Sullivan) | **FAILURE (IRL shirt)** / **DETECTED (designer)** | Ballot creator rejects colliding or lookalike **official** sequences (party + candidate + uniqueness). A decoy shirt is statute. |
| Partisan poll worker marks ballot for non-verifying voter | **FAILURE** (individual) | Assisted marking by single partisan worker; voter never verifies. Gist/[VRA §208](https://www.law.cornell.edu/uscode/text/52/10508): both-party observers + voter-chosen assistant. Residual if the voter still does not look. |
| Provisional side door (photo-swapped IDs) | **FAILURE → patched** | Crew triggers provisionals on dormant real registrants; ACK never fires |
| Check-in ACK bypass via provisionals | **FAILURE → patched** | Same as above; provisionals counted after adjudication |
| Last names ending in Z | Observation / residual | Demographic proxy attack on rolls |
| Fake Dan Sullivan | **DETECTED (designer)** | Same-name pair without unique sequences is a designer bug. Residual is IRL shirt and voter confusion before publish. |
| Tom Sawyer | Observation / residual | Dead-and-alive or moved voters left on rolls |

## Academic / literature (voting-machine and Bush v. Gore era)

These map onto the crowd-sourced rows or onto paper-custody residuals. Do not treat as a second unknown set.

- Ballot stuffing / chain-of-custody breaks (paper or electronic)
- Vote flipping on scanners or tabulators
- Vote supplementing (adding votes without removing others)
- Butterfly / poorly designed ballot confusion
- Provisional ballot abuse or selective acceptance
- Machine interpretation vs paper mismatch (undetected if RLA is weak)
- Insider with dual control of ballot production and scanning
- Denial-of-service via flood of challenges / provisional adjudications
- Ghost voters / deceased left active (classic list-maintenance failure)
- Same-name candidate confusion (no unique identifier)
- Observer suppression or restricted access
- Soft-delete / roll purge timed after the continuous-audit window
- Reconciliation that passes because paper and electronic totals are both altered

## Status of the design

Most mass or patterned attacks are **DETECTED** by public aggregates, last-name (and first-name) frequencies, multi-party endorsement, canaries, triple counting, or RLA expansion.

**IRL, not software** (do not hunt a code fix):

- **Lookalike emoji:** ballot creator **rejects** colliding or lookalike official sequences ([28](architecture/28-emoji-sequences.md)). Party slot, candidate slot, extra uniqueness. A decoy shirt is a crime ([18](architecture/18-policy-out-of-band.md)). Software cannot arrest a shirt.
- **One office owns production + custody + observers:** dystopian capture of the physical world. Gist paper-custody rules (role separation, dual seals, live observation) are **in-real-life** procedure. If an attacker also owns the observers, software cannot invent a signal. Door-count vs processed sheets still catches stuffing that does *not* match both sides.

Individual unverified assist remains a single-ballot residual even with both-party observers if the voter never looks at the paper.

Patches already in the baseline: provisional ACK, rate-limited canaries, stray-mark canonical replacement, dual-party assisted marking ([VRA §208](https://www.law.cornell.edu/uscode/text/52/10508) + gist), decoy materials illegal (policy), mulligan as a government decision with pay-anyway. Statutes and standards: [REFERENCES.md](sources/REFERENCES.md).

## Unit tests (want)

Build Python harness tests around these attacks. Each **DETECTED** and **FAILURE → patched** row should become a fixture: inject the attack, assert the public or ledger signal fires (frequency spike, withholding, dual-scan mismatch, provisional ACK, door-count vs sheet-count, etc.).

Do **not** encode IRL rows as failing unit tests. Operator uniqueness of emoji sequences *can* be a test (designer rejects lookalikes). Shirt policing and dystopian sole-office capture cannot.

Registration DETECTED / patched rows: [tests/harness/test_registration_attacks.py](../tests/harness/test_registration_attacks.py). Capture DETECTED rows: [tests/harness/test_capture_attacks.py](../tests/harness/test_capture_attacks.py) (stuffing vs people identity, mark-flip disagreement). Designer emoji reject: [tests/harness/test_emoji_designer.py](../tests/harness/test_emoji_designer.py) (grok.com disambiguation example; two smiles still reject; example list is not the law). Do not encode IRL shirt / sole-office as failing tests.
