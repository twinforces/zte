# BusDriver

## Why

Image-set ready and counter jobs need fan-out. Redis Streams will change. CQRS handlers must not import a Redis SDK. The bus is not the ledger and not OpenSearch.

## Contract

- `publish(stream, payload)` — stream is one of `zte:image-set-ready`, `zte:counter-jobs`, `zte:canary-tokens`.
- CQRS HTTP remains the command/query surface. The bus is fan-out only.

**Default:** `NullBusDriver`. Pytest uses `MemoryBusDriver`. Live Redis Streams is `RedisBusDriver` when `ZTE_REDIS_URL` is set (`AOF` + replica before a real election). Pytest never boots Redis; tests inject a fake `xadd` client. Capture `PublishImages` fans out `zte:image-set-ready` then `zte:counter-jobs` (`kind: count`). Set ids may sit in the payload, not on meters. Registration `LoadCanaryEnvelope` fans out `zte:canary-tokens` with stuffed count, not precinct or slip ids. Fan-out failure must not unwind the command. Do not fan out `zte:counter-jobs` after occupancy agreement.

Meters wrap the port as `publish.BusDriver` (`ObservedBusDriver`). Publish failures also `count(publish.BusDriver.error)`. Stream names, set ids, and ballot ids are not tags.

**Forbidden:** importing Redis from a handler; using the bus as a second API; mixing cache keys with election streams.
