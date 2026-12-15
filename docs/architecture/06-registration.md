# 06 — Registration and roll

## Why

The roll is the highest-value target for a toxic office. Mutations must be multi-party, append-only, and mirrored. Voters get a personal view that acknowledges participation without revealing marks.

## Services (design)

- Permissioned ledger (Fabric-style peers, orderers, chaincode) behind `LedgerDriver`.
- Registration service: VRI-shaped commands, soft-delete only, endorsement policy (parties + jurisdiction; exact M-of-N is an [open question](14-open-questions.md)).
- Oracle adapters: eligibility and aliveness. Office-run oracles are insufficient alone.
- Precinct mirrors: read replicas of permissioned facts for poll operations; they cannot silently drop `valid=false` history.
- Personal-view: status, public aggregates, participation ACK, provisional ACK.
- Canary issuance: rate-limited public page-id, external oracle enforcement.
- Official hardware-key enrollment: FIDO2/PIV, ledger-recorded.

## Invariants here

No hard erase. No personal-view field that is the ordinary ballot. Canary page-ids are scarce on purpose.
