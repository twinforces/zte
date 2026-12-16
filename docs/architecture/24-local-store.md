# 24 — Local store: DuckDB, not Postgres

## Why

The permissioned facts already live on the ledger (Fabric first). A second always-on SQL server is extra attack surface and extra ops for a precinct laptop or a developer harness. **DuckDB** is an embedded file. That is enough for local CQRS read models, harness fixtures, and console working sets.

OpenSearch remains the **public** bulletin board and dashboard search. Redis Streams remains the bus. Neither is replaced by DuckDB.

## What DuckDB is for

- Materialized query views of ledger facts (roll status as seen here, coupon inventory cache, last `as_of`).
- Counter and RLA scratch (image-set indexes that are not the public BB).
- Python harness and synthetic runs.

Rebuild from ledger + object store if the file is deleted. Losing a DuckDB file must not lose an election.

Registration HTTP: `ZTE_LEDGER=fabric` (uvicorn default) dual-writes every `append_fact` to the native gateway, then DuckDB. On boot, Fabric `ListFacts` becomes a uniform JSON array (`id`, `fact_type`, `body_json`) and DuckDB `read_json` projects it — import is the fast path, not a Python row loop. Pytest `create_app(":memory:")` stays the fake. A down gateway leaves an empty cache until the lab is up.

## What it is not

- Not the ledger. No soft-delete history lives only here.
- Not a multi-writer network database. One writer per file (or one file per process). Do not pretend it is Postgres-for-the-county.
- Not the public aggregate store (OpenSearch).

## Driver

A `LocalStoreDriver` (or the existing services' private files) talks DuckDB. Tests can swap an in-memory DuckDB. A Fabric-backed `LedgerDriver` fake for Jepsen is still JSON over the ledger port, not "DuckDB is Fabric." Two DuckDB folders are not a Jepsen cluster. [13-jepsen-ledger.md](13-jepsen-ledger.md).
