# 13 — Jepsen-style ledger acceptance

## Why

The **principle** is double-entry in ink: every fact has a counter-fact, nothing is erased, third parties can read the book. [Hyperledger Fabric](https://hyperledger-fabric.readthedocs.io/) is the first implementation **because it exists**, not because the brand is the architecture. `LedgerDriver` is the port. A future non-Fabric backend that passes this suite is a valid driver.

A ledger that loses a soft-delete, dual-writes a voter, or heals a partition by erasing history is worse than a disposable DuckDB file. No implementation is accepted until the suite below passes.

## Suite (minimum)

- Concurrent `soft_delete` on the same voter record id: exactly one surviving `valid=true` chain, all attempts attributed, no lost facts.
- Partition between peers/orderers: no silent split-brain roll; clients see explicit failure or a single endorsed history after heal.
- Process crash during endorsement: no phantom registration; retries are idempotent.
- Clock skew on endorsing peers: facts still order by ledger sequence, not by wall clocks. Wire timestamps remain UTC [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) as claims, not as the ordering key.
- Forbidden API: any hard-delete, compact-with-drop, or "privacy purge" that removes bytes of a previously endorsed fact. Presence of that method fails the suite. A presidential / act-of-Congress purge is not modeled as a driver call.

## Harness

Python test harness later. The suite talks only to `LedgerDriver` JSON, so a fake ledger can fail the same tests as Fabric.
