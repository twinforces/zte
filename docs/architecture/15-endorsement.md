# 15 — Endorsement (3-of-5) and withholding as attack

## Why

A 2-of-3 policy with government as a required signer lets one party plus gov steamroll, or lets one withholder freeze the roll. Default is **3 of 5**. Government is a seat we cannot remove. Silence is not consent. **Withholding endorsement is an attack channel** and must be visible on the public bulletin board.

## In plain English

**Endorsement here is not political backing of a candidate.** It is co-signature of a ledger fact.

When someone tries to add, change, or soft-delete a voter, or to change an election knob, that is not a clerk typing into a private database. It is a **proposal** on the public ledger. Named seats (government, parties, civic observer, auditor, as the jurisdiction lists them) must **sign that proposal** with their hardware keys. Default: **three of five** seats. Until enough signatures exist, the mutation is `pending`, not live.

That is the same idea as dual-control on a vault: more than one independent key. It is the [Hyperledger Fabric](https://hyperledger-fabric.readthedocs.io/) word "endorsement" used for election-office mutations, not a campaign endorsement.

## Default policy

`ZTE.EndorsementPolicy`: `m=3`, `n=5`. Seats are named on the ledger (example: government, party A, party B, civic observer, auditor). Exact seat labels are jurisdiction data. Government is always one of the N seats.

The integers `m` and `n` are **ledger data**, not compiled constants. That is the generalization for truly toxic cases: add pre-registered alternate seats (raise N) or raise M. Do not silently drop M to "get things done."

## What needs 3-of-5

**The voter roll** (`RegisterVoter`, `SoftDeleteVoter`) and later **election knobs**. That is the toxic-office case: patterned add/drop of a name cohort, freeze games, one key rewriting who may vote.

**Election definition is not that.** `DefineContest`, `DefineOption`, `AssignStyleContest`, `PublishBallotDefinition`, `IssueBallotSheet`, and their soft-deletes are a **government clerk task**. Typesetting Mayor and Measure A, and which precincts get a local levy, is boring office work. One gov key, immediately live, still append-only (no hard-delete). Other seats get `gov_required`. Parties still see the face on `/official`; they do not co-sign the oval placement. `IssueBallotSheet` signs stock with a demo issue key (not PIV yet); 3-of-5 still does not sit on every sheet.

Putting 3-of-5 on every candidate name would turn a clerk afternoon into a withholding channel without protecting the roll.

## What 3-of-5 does not mean

- Not "gov plus any two." Gov is a seat, not a super-vote.
- Not "wait forever for the fifth signature."
- Not "treat timeout as an automatic yes."

## Withholding

When a mutation is proposed:

1. The proposal is a ledger fact (`pending`).
2. The bulletin board lists which seats have signed and which have not (`as_of`).
3. `pending_sla_seconds` starts. **How long is governance**, set with the policy (3-of-5), not compiled. If a required signature does not arrive, emit `ZTE.EndorsementWithholding` (EEL + BB). That event is detection.

After SLA, allowed outcomes (which class of command uses which outcome is also governance, published with the policy):

- **Status quo:** refuse the mutation. Safe default for `SoftDeleteVoter` and anything that shrinks the roll.
- **Expand N:** activate a pre-registered alternate endorser (court, neighboring jurisdiction, additional civic seat). This is the toxic-case generalization. Alternates are enrolled before election day, not invented mid-crisis.
- **Freeze:** stop further roll mutations and raise a mulligan-class ops event if withholding is systematic.

Never encode "gov absent, proceed anyway" as a hidden branch. If government withholds, it is the same withholding event as a party withholding.

## Hard delete

There is no `hard_delete` on `LedgerDriver`. A true byte-erasure would be a constitutional-scale ceremony (presidential approval, act of Congress, equivalent). That is so costly it is not a product feature. If a handler implements ordinary hard erase, it is a **bug**. Jepsen suite fails the driver.
