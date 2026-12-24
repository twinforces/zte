# 13 — Jepsen-style ledger acceptance

## Why

The **principle** is double-entry in ink: every fact has a counter-fact, nothing is erased, third parties can read the book. [Hyperledger Fabric](https://hyperledger-fabric.readthedocs.io/) is the first implementation **because it exists**, not because the brand is the architecture. `LedgerDriver` is the port. A future non-Fabric backend that passes this suite is a valid driver. **Reads are not consensus.** Whoever has the blocks has the facts. Do not put a secrecy-sensitive join (voter→sheet `U`) on the ledger and then hope chaincode rate-limits queries.

A ledger that loses a soft-delete, dual-writes a voter, or heals a partition by erasing history is worse than a disposable DuckDB file. No implementation is accepted until the suite below passes.

## Suite (minimum)

- Concurrent `soft_delete` on the same voter record id: exactly one surviving `valid=true` chain, all attempts attributed, no lost facts.
- Partition between peers/orderers: no silent split-brain roll; clients see explicit failure or a single endorsed history after heal. Soft-delete is refused the same way as append.
- Process crash during endorsement: no phantom registration; retries are idempotent.
- Clock skew on endorsing peers: facts still order by ledger sequence, not by wall clocks and not by UUIDv7. Wire timestamps remain UTC [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) as claims, not as the ordering key.
- Forbidden API: any hard-delete, compact-with-drop, or "privacy purge" that removes bytes of a previously endorsed fact. Presence of that method fails the suite. A presidential / act-of-Congress purge is not modeled as a driver call.

## Harness

Python tests talk only to `LedgerDriver` JSON, so a fake can fail the same tests as Fabric.

Laptop suite: `pytest tests/harness/test_jepsen_ledger.py`. DuckDB fake plus a `PartitionedLedgerDriver` nemesis that wraps any `LedgerDriver` (Duck or Fabric mock): refuse append and soft-delete, then heal. Optional `obs` counts `partition.LedgerDriver` (no record ids). Crash is close-and-reopen a DuckDB file. Native Fabric gateway is the same port when it is up; extra folders are not a cluster.

**One laptop is enough for the first slice.** Classic Jepsen is processes plus a nemesis (kill, `SIGSTOP`, refuse a localhost port), not a second physical computer. Do that against the DuckDB fake *and* the native Fabric gateway.

**What extra folders are not.** Two DuckDB files in two directories test a cache, not ink. Two Fabric crypto trees on one kernel without a partition nemesis are the same dual-control theater as one peer. One clock, one disk, one `iptables` story.

**What still waits on more machines (or honest VMs with independent clocks).** Real WAN partitions, quorum loss across sites, clock skew that is not `libfaketime`. Do not block the port suite on that fleet. The Fabric gateway mock already orders `list_facts` by invoke sequence, not `issued_at`.
