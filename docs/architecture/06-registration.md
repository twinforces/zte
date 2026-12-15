# 06 — Registration and roll

## Why

The roll is the highest-value target for a toxic office. Mutations must be multi-party, append-only, and mirrored. Voters get a personal view that acknowledges participation without revealing marks.

This slice of the design comes from the public election-infrastructure gist (private PII, public aggregates, freeze cutoff, precinct mirrors, provisionals). Provenance: [election-infrastructure-gist.md](../sources/election-infrastructure-gist.md).

## Services (design)

- Permissioned ledger (Fabric-style peers, orderers, chaincode) behind `LedgerDriver`.
- Registration service: VRI-shaped commands, soft-delete only, **3-of-5 endorsement**. Government is a seat. Withholding is an attack. Policy details: [15-endorsement.md](15-endorsement.md).
- Oracle adapters: eligibility and aliveness. Office-run oracles are insufficient alone.
- Precinct mirrors: read replicas of permissioned facts for poll operations; they cannot silently drop `valid=false` history.
- Personal-view: status, public last-name and first-name frequencies, participation ACK, provisional ACK.
- Canaries: precinct hourly **envelope**, walk-up claim, page-id after commit. [23-canary-oracle.md](23-canary-oracle.md).
- Official hardware-key enrollment: FIPS 201 PIV, ledger-recorded. [25-auth-piv.md](25-auth-piv.md).

## Invariants here

No hard erase (a hard-delete handler is a bug). No personal-view field that is the ordinary ballot. Public frequency tables are counts only. Canary slips unused this hour do not carry over.
