# 27 — Government decisions (not compiled)

Software detects, records, and publishes. **Government** (the jurisdiction: statute, canvass board, 3-of-5 policy on the ledger) chooses numbers and whether to re-run. Implementers do not hide these in headers. Changing a knob is a 3-of-5 fact on the bulletin board unless this list says it is a later political act (mulligan).

Harness examples in Python tests are not law.

## After detection (political acts)

| Decision | Why it is not automatic | Note |
|---|---|---|
| **Mulligan** (re-run this contest) | Race may not matter, error may be small, they may save the money. Detection is enough for future elections and for naming people. | [10](10-audit-ops.md) |
| **Who pays, how much** | Bad actors still pay even if there is no mulligan. Amounts and collection are statute. | [18](18-policy-out-of-band.md) |
| Freeze ordinary counting until a new election id | Optional with a mulligan, not a detector side effect. | [10](10-audit-ops.md) |

## Endorsement

| Decision | Architecture default | Note |
|---|---|---|
| `m` / `n` | Start 3-of-5; gov is a permanent seat | [15](15-endorsement.md) |
| Seat labels (who occupies N) | Jurisdiction data | [15](15-endorsement.md) |
| Pre-registered alternate seats (expand-N) | Named before the crisis | [15](15-endorsement.md) |
| `pending_sla_seconds` | Knob; silence is withholding, not yes | [21](21-governance-knobs.md) |
| After SLA: status-quo / expand-N / freeze | Published with the policy; which class of command uses which | [15](15-endorsement.md) |

## Roll and canaries

| Decision | Architecture default | Note |
|---|---|---|
| Ballot-qualified `party_id` list | Election definition, not a ZTE builtin | [14](14-open-questions.md) |
| Registration freeze cutoff | Published pre-election; post-cutoff facts do not change the check-in mirror | gist / [06](06-registration.md) |
| Canary envelope size this hour | Physical slips stuffed; may start `1 * party * hour` | [23](23-canary-oracle.md) |
| **Optional checksum** (`E` from slip + `U` from paper) | Off unless they turn it on. Canaries still exist either way. | [22](22-identity.md), [11](11-clients-mvvm.md) |
| Provisional objection window | Gist example 7–10 days; statute | gist |

## Counting and capture

| Decision | Architecture default | Note |
|---|---|---|
| RLA risk limit `alpha` | Example 0.05 in tests only | [21](21-governance-knobs.md) |
| RLA stratification (precinct, batch, …) | Parameter list | [21](21-governance-knobs.md) |
| Mark-fill threshold | Start 0.10 | [21](21-governance-knobs.md) |
| Vote-for-1: most-filled box | Start that way | [21](21-governance-knobs.md) |
| `mark_fill_tie_epsilon` | Start 0.02 until real ballots | [21](21-governance-knobs.md) |
| Scanner **qualification** tightness (B/W, stretch pixel grid) | Live path stays vote boxes | [19](19-wire-ballot.md) |

## Not government (architecture)

Paper as truth, soft-delete only, image-only scanners, triple count, ACK for ordinary voters, PIV for officials, MIT, no hard-delete button, no DRE. Those are not knobs.
