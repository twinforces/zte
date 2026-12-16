# 27 — Government decisions (not compiled)

Software detects, records, and publishes. **Government** (the jurisdiction: statute, canvass board, 3-of-5 policy on the ledger) chooses numbers and whether to re-run. Implementers do not hide these in headers. Changing a knob is a 3-of-5 fact on the bulletin board unless this list says it is a later political act (mulligan).

Python tests may use example numbers. Production knobs are **election-operator control** and must be **public** on the bulletin board with the election definition. They are not secret harness constants.

## After detection (political acts)

| Decision | Why it is not automatic | Note |
|---|---|---|
| **Mulligan** (re-run this contest) | Race may not matter, error may be small, they may save the money. Detection is enough for future elections and for naming people. | [10](10-audit-ops.md) |
| **Who pays, how much** | Bad actors still pay even if there is no mulligan. Amounts and collection are statute. | [18](18-policy-out-of-band.md) |
| Freeze ordinary counting until a new election id | Optional with a mulligan, not a detector side effect. | [10](10-audit-ops.md) |

## Endorsement (co-signature, not campaign backing)

See [15-endorsement.md](15-endorsement.md) for the human-language definition.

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
| Ballot-qualified `party_id` list | Who qualified for **this** ballot (lines, canary envelope density, optional overlay seats, **party emoji slot**). Not a ZTE hardcoded Democrat/Republican table. Counties publish it with the election definition. | [14](14-open-questions.md), [28](28-emoji-sequences.md) |
| Official **emoji allow-list** (distinctive glyphs only) | Published with the election definition. Sloppy construction: **one fully-qualified glyph per Unicode emoji group**. Example list is not the law. | [28](28-emoji-sequences.md) |
| Emoji uniqueness / lookalike tightness | Designer reject; start conservative | [28](28-emoji-sequences.md) |
| Registration freeze cutoff | **Legislative**, negotiated with counties on how fast they can respond. Trade-off: short freeze ([HAVA](https://www.law.cornell.edu/uscode/text/52/21082) provisionals plus a good registration system can go as short as **7 days** before election; seven days is not a number in the statute) vs time for people to **notice a hacked roll**, sound the alarm, and fix it. Post-cutoff facts do not change the check-in mirror. | gist / [06](06-registration.md) |
| Canary envelope size this hour | Physical slips stuffed; may start `1 * party * hour` | [23](23-canary-oracle.md) |
| Canary two-part id (`C` on slip QR + `U` on paper) | Locked. Pages keyed by `SHA-256(C || U)`. Envelope **size** is still theirs. | [22](22-identity.md), [23](23-canary-oracle.md) |
| Provisional objection window | Gist example 7–10 days; statute | gist |

## Counting and capture

| Decision | Architecture default | Note |
|---|---|---|
| RLA risk limit `alpha` | Example 0.05 in tests only | [21](21-governance-knobs.md) |
| RLA stratification (precinct, batch, …) | Parameter list | [21](21-governance-knobs.md) |
| Mark-fill threshold | Start 0.10 | [21](21-governance-knobs.md) |
| Vote-for-1: most-filled box | Start that way | [21](21-governance-knobs.md) |
| `mark_fill_tie_epsilon` | **Derived:** `0.5 * mark_fill_threshold` (at 10% fill, epsilon is 5%) | [21](21-governance-knobs.md) |
| Scanner **qualification** tightness | Floor: 300 dpi optical, fiducial residual ≤ 2 px, box residual ≤ 1 px, 1-pixel stretch grid, published B/W, [VVSG 2.0](https://www.eac.gov/voting-equipment/voluntary-voting-system-guidelines) 1.1.6-H 1 mm pencil line. Live path stays vote boxes. Jurisdiction may tighten. | [19](19-wire-ballot.md) |

## Not government (architecture)

Paper as truth, soft-delete only, image-only scanners, triple count, ACK for ordinary voters, PIV for officials, MIT, no hard-delete button, no DRE. Those are not knobs.
