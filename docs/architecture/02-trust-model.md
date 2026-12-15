# 02 — Trust model

## Why

If the architecture assumes a benign clerk, a compromised clerk is invisible. ZTE treats every privileged digital actor as able to lie, omit, or equivocate. The recovery is physical paper plus public, replayable evidence.

## Actors and what we assume

- **Voter:** may be coerced or confused; is not asked to trust the office. Personal-view shows status and ACKs, never ordinary ballot content.
- **Election office / EMS operator:** toxic by default. Can attempt extra ballots, roll edits, scanner firmware tricks, or suppressed canaries. Cannot be the sole source of "the count is correct."
- **Official with hardware key:** can sign commands that the ledger will record. Signing is attribution, not correctness. Multi-party endorsement is required for roll mutations.
- **Scanner:** untrusted computer. May only emit PNG + device id + timestamp. Dual agreement plus later public images constrain it.
- **Counter implementations:** untrusted individually; trusted only in agreement or in documented disagreement that triggers process (mulligan / RLA expansion).
- **Oracles (eligibility, aliveness, canary, test-ballot):** external. The office does not solely control commit/reveal. Reveal is after image commitment.
- **Observers / captains:** dual-party witnesses for assisted marking and incident reports. Their intake is evidence, not a veto hidden from the public board.
- **Public:** can read bulletin-board aggregates, lastname frequencies, commitments, published images, and counter validation artifacts.

## Privilege that does not exist

There is no role whose token makes a tally authoritative. There is no API that hard-deletes a registration or an image commitment. There is no scanner API that returns contest totals.

## Data classes

- **Secret:** ordinary voter-ballot association, unmarked personal identifying overlay on ordinary images.
- **Permissioned:** roll facts, hardware-key enrollment, endorsement sets, oracle enrollments. Ledger.
- **Public:** ERR-shaped aggregates, lastname frequencies, image commitments, cleaned ordinary images, full canary/test images, disagreement events, mulligan triggers.
- **Operational:** GELF logs, traces, metrics. Not a substitute for EEL election events.
