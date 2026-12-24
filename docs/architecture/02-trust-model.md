# 02 — Trust model

## Why

If the architecture assumes a benign clerk, a compromised clerk is invisible. ZTE treats every privileged digital actor as able to lie, omit, or equivocate. The recovery is physical paper plus public, replayable evidence.

## Actors and what we assume

- **Voter:** may be coerced or confused; is not asked to trust the office. Ordinary personal-view is **you voted, we got it**. Canary holders may see the rate-limited public page-id view. Never ordinary contest choices. **Vote selling:** mail/VBM is not fixable — the seller has the paper, so a photo of marks plus `U` is a receipt of that sheet. In-person `U` is random at the door, so a toxic office cannot pre-assign a bought ballot. Outing after the fact needs **both** maps: voter→`U` (`RecordBallotIssued`) and `U`→scan (`ImageSet`). Close uses that join for counts, not marks. The named join query is throttled (`VoterSheetJoin`); a precinct dump is `ZTE.JoinThrottleEvent`. Extra `U`s and roll edits stay the wholesale channel (door≈paper, 3-of-5). Counted-as-row-*k* still needs `C||U`.
- **Election office / EMS operator:** toxic by default. Can attempt extra ballots, roll edits, scanner firmware tricks, or suppressed canaries. Cannot be the sole source of "the count is correct."
- **Official with hardware key:** can sign commands that the ledger will record. Signing is attribution, not correctness. Multi-party endorsement is required for roll mutations.
- **Scanner:** untrusted computer. May only emit PNG + device id + timestamp. Dual agreement is Mark/No-Mark wire ballots, not pixels.
- **Counter implementations:** untrusted individually; trusted only in agreement or in documented disagreement that triggers process (mulligan / RLA expansion).
- **Oracles (eligibility, aliveness, canary, test-ballot):** external. The office does not solely control commit/reveal. Reveal is after image commitment.
- **Observers / captains:** dual-party witnesses for assisted marking and incident reports. Their intake is evidence, not a veto hidden from the public board.
- **Public:** can read bulletin-board aggregates, last-name and first-name frequencies, commitments, published images, and counter validation artifacts.

## Privilege that does not exist

There is no role whose token makes a tally authoritative. There is no API that hard-deletes a registration or an image commitment. Shipping one is a bug. There is no scanner API that returns contest totals. There is no DRE that replaces paper.

## Data classes

- **Secret:** ordinary voter-ballot association.
- **Permissioned:** roll facts, hardware-key enrollment, endorsement sets, oracle enrollments, **original marked ordinary ballot images**. Ledger plus object store ACLs.
- **Public:** ERR-shaped aggregates, last-name and first-name frequencies, image commitments, **canonical** ordinary images plus substitution metadata, full canary/test images, disagreement events, mulligan triggers, pending-endorsement and withholding events.
- **Operational:** GELF logs, traces, metrics. Not a substitute for EEL election events.
