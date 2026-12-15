# 13 — Jepsen-style ledger acceptance

## Why

A permissioned ledger that loses a soft-delete, dual-writes a voter, or heals a partition by erasing history is worse than Postgres. The ledger is not a driver until the suite below passes.

## Suite (minimum)

- Concurrent `soft_delete` on the same voter record id: exactly one surviving `valid=true` chain, all attempts attributed, no lost facts.
- Partition between peers/orderers: no silent split-brain roll; clients see explicit failure or a single endorsed history after heal.
- Process crash during endorsement: no phantom registration; retries are idempotent.
- Clock skew on endorsing peers: facts still order by ledger sequence, not by wall clocks. Wire timestamps remain UTC ISO-8601 as claims, not as the ordering key.
- Forbidden API: any hard-delete, compact-with-drop, or "privacy purge" that removes bytes of a previously endorsed fact.

## Harness

Python test harness later. The suite talks only to `LedgerDriver` JSON, so a fake ledger can fail the same tests as Fabric.
