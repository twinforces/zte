# 05 — Driver ports

## Why

Imaging, ledger, oracles, counters, notifications, and object storage will change. The rest of the system must not. A driver is a narrow interface. Live Fabric and an in-memory fake implement `LedgerDriver` with the same JSON DTOs. Local scratch is DuckDB, not a second ledger. Tests may inject faults; that is not a product "red-team catalog."

Details: [docs/contracts/drivers/](../contracts/drivers/).

## Ports

- **ImagingDriver:** `emit_image` -> PNG bytes + `device_id` + `captured_at`. No totals. Dual physical scanners are two instances; agreement compares `ZTE.WireBallot` values, not this port. Live: [eSCL](https://mopria.org/mopria-escl-specification)/AirScan; lab hopper for tests.
- **PrintDriver:** `submit_pdf` of the cached-style letter book. IPP/AirPrint via CUPS. Not a typesetter.
- **LedgerDriver:** append facts; `soft_delete` with attribution; 3-of-5 endorsement; withholding events. No hard delete method exists. Jepsen hits this port on one laptop first ([13](13-jepsen-ledger.md)). Fabric is the first impl. Another crypto ledger could implement the same JSON; the ink is the thing.
- **OracleDriver:** eligibility, aliveness, canary `1*party*hour` per precinct, test-ballot commit/reveal of a `ZTE.WireBallot`. Reveal after shuffle and image commitment.
- **CounterDriver:** image set id in; NIST [CVR](https://doi.org/10.6028/NIST.SP.1500-103) report + [ERR](https://doi.org/10.6028/NIST.SP.1500-100r2)-shaped contest results + interpretation log hash out. Implementations: C++, Go, Rust.
- **OccupancyDriver:** agreed `WireBallot` bits for RLA. Counting writes the memory impl. Audit reads `GET /queries/OccupancyWires` (`HttpOccupancyDriver`, `ZTE_COUNTING_URL`). Not a clerk CVR body.
- **BulletinBoardDriver:** public ERR aggregates, last-name and first-name frequencies, image-set index, substitution metadata (not original marked images). Backed by OpenSearch. Not the ledger.
- **ObjectStoreDriver:** blobs by [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of bytes. Originals immutable. Canonical images are new objects.
- **NotificationDriver:** thin wrap around **mobile OS** (and web) notification APIs. Out-of-band ACKs (participation, provisional). Never includes ordinary ballot content. There is no extra notification product.
- **BusDriver:** Redis Streams fan-out (`zte:image-set-ready`, `zte:counter-jobs`, `zte:canary-tokens`). Not CQRS. Not the ledger. Default Null. [16](16-bus-nats-vs-redis.md).
- **ObservabilityDriver:** `count` / `span` at CQRS HTTP. Default **Null** sink (goes nowhere). Live later is OpenTelemetry Protocol (OTLP) to Tempo. Grafana is native or Compose, not imported by handlers. [12](12-observability.md).

## Indistinguishability

CQRS handlers talk only to ports. Tests swap implementations without changing handlers. If a handler imports Fabric, OpenSearch, Grafana, or an OTLP SDK directly, that is an architecture defect.
