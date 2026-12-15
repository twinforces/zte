# Registration service (slice 1)

**Why:** The roll is the highest-value target. Mutations must be pending until 3-of-5 co-signs. Public sees counts and name frequencies, not PII. Ordinary personal view is ACK-shaped status, not a ballot.

**How:** FastAPI `POST /commands/{name}` and `GET /queries/{name}`. DuckDB `LedgerDriver` fake (append-only facts; no hard-delete method). Bootstrap five seats for tests. Freeze cutoff is published data: post-cutoff facts still append, precinct mirror ignores them.

Fabric pin: **2.5.16** LTS ([infra/fabric/VERSION](../../infra/fabric/VERSION)). Thin driver: `fabric_ledger.py` (JSON invoke to a gateway; tests mock it). Live HTTP still uses the DuckDB fake until a network is stood up.

Not this slice: AirScan, canaries, scanners, live Fabric peers.

