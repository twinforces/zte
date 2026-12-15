# 06 — Registration and roll

## Why

The roll is the highest-value target for a toxic office. Mutations must be multi-party, append-only, and mirrored. Voters get a personal view that acknowledges participation without revealing marks.

## Services (design)

- Permissioned ledger (Fabric-style peers, orderers, chaincode) behind `LedgerDriver`.
- Registration service: VRI-shaped commands, soft-delete only, **3-of-5 endorsement**. Government is a seat. Withholding is an attack. Policy details: [15-endorsement.md](15-endorsement.md).
- Oracle adapters: eligibility and aliveness. Office-run oracles are insufficient alone.
- Precinct mirrors: read replicas of permissioned facts for poll operations; they cannot silently drop `valid=false` history.
- Personal-view: status, public aggregates, participation ACK, provisional ACK.
- Canary coupons: 3-of-5 **mint**, party **redeem** with one key, **Patriots** auto-redeem on check-in. [23-canary-oracle.md](23-canary-oracle.md).
- Official hardware-key enrollment: FIDO2/PIV, ledger-recorded.

## Invariants here

No hard erase (a hard-delete handler is a bug). No personal-view field that is the ordinary ballot. Canary coupons are scarce; unused ones expire in public.
