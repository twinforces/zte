# LedgerDriver

## Why

The roll and commitments need multi-party history that a single office cannot rewrite. The port is smaller than Fabric so a Jepsen fake can fail the same tests.

## Contract

- `append(fact)` — permissioned facts (VRI ids, image commitments, key enrollments, EEL-adjacent events).
- `soft_delete(ZTE.SoftDeleteAttribution)` — `valid=false` only; attribution required.
- `query(id)` — current view plus history. History is not optional.
- Endorsement metadata on mutating calls. Default policy 3-of-5; pending proposals and `ZTE.EndorsementWithholding` are facts. Silence is not an auto-approve.

**Forbidden:** hard delete, purge, compact-away, rewrite-in-place. Those methods are bugs.

First impl pin: Hyperledger Fabric **2.5.16** ([infra/fabric/VERSION](../../../infra/fabric/VERSION)). Thin Python adapter: `services/registration/fabric_ledger.py`. Uvicorn dual-writes facts to the native gateway; DuckDB is the working set and the pytest fake. Native laptop lab (no Docker): [infra/fabric/native](../../../infra/fabric/native/). Not accepted as a production driver until [13-jepsen-ledger.md](../../architecture/13-jepsen-ledger.md) passes. MSP/TLS is enrolled who/what/where (Crypto Fairy), not a substitute for paper or PIV.
