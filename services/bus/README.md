# Bus

**Why:** Fan-out (image-set ready, counter jobs, canary tokens) is not CQRS and not the ledger. The port is `BusDriver`. The default implementation is a stub that discards.

**How:** `publish(stream, payload)` on three `zte:` stream names. Null default. Memory for pytest. Observed meters are `publish.BusDriver`. Payload ids are not tags. `fanout` swallows export errors. Capture `PublishImages` emits `zte:image-set-ready` then `zte:counter-jobs`. Registration `LoadCanaryEnvelope` emits `zte:canary-tokens`. Live Redis Streams is `ZTE_REDIS_URL` (`RedisBusDriver` XADD). Pytest never boots Redis. Handlers must not import a Redis client.
