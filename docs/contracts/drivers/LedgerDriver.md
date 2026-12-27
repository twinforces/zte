# LedgerDriver

## Why

The roll and commitments need multi-party history that a single office cannot rewrite. The port is smaller than Fabric so a Jepsen fake can fail the same tests.

## Contract

- `append(fact)` — permissioned facts (VRI ids, image commitments, key enrollments, EEL-adjacent events).
- `soft_delete(ZTE.SoftDeleteAttribution)` — `valid=false` only; attribution required.
- `query(id)` — current view plus history. History is not optional.
- Fabric `GetHistoryForKey` versions one world-state key. ZTE fact ids are unique, so a voter’s trail is every fact that mentions that id (`GET /queries/RecordHistory?id=`), not overwrites of one key. World state is a cache; the block file is the journal.
- Collect who / what / when / why on append: `actor_key_id` (enrolled card), `@type`, UTC `at`, `CommandMeta.why` on the session, and `reason` on removals and compensations (`reason` wins in RecordHistory). Command HTTP also stamps `client_ip` (ASGI peer, not `X-Forwarded-For`) and `user_agent` (truncated ASCII). JSON cannot set those. Queries do not append them. They are not meter tags.
- Endorsement metadata on mutating calls. Default `ZTE.EndorsementPolicy` m/n for pending commands; pending proposals and `ZTE.EndorsementWithholding` are facts. Silence is not an auto-approve.

**Forbidden:** hard delete, purge, compact-away, rewrite-in-place. Those methods are bugs.

Meters wrap the port as `append.LedgerDriver` / `query.LedgerDriver` / `list_facts.LedgerDriver` / `soft_delete.LedgerDriver` (`ObservedLedgerDriver`). Registration `create_app` installs that wrap on Fabric. Fact ids are not tags. `PartitionedLedgerDriver` times successful `append` / `soft_delete` and counts `partition.LedgerDriver` on refuse.

First impl pin: Hyperledger Fabric **2.5.17** ([infra/fabric/VERSION](../../../infra/fabric/VERSION)). Handlers talk only to `LedgerDriver`. Fabric is one plug; DuckDB is the pytest fake (`DuckLedgerDriver`). The Python adapter (`services/registration/fabric_ledger.py`) is the test/harness client of that port, not a second ledger. Native laptop lab (no Docker): [infra/fabric/native](../../../infra/fabric/native/). Laptop Jepsen: [13-jepsen-ledger.md](../../architecture/13-jepsen-ledger.md) / `tests/harness/test_jepsen_ledger.py`. MSP/TLS is enrolled who/what/where (Crypto Fairy), not a substitute for paper or PIV.
