# 16 — Async bus: NATS vs Redis Streams

**Chosen: Redis Streams.** NATS is not in the production stack. Do not run both.

The comparison below stays so we remember why. CQRS HTTP remains the command/query surface. Redis Streams is for fan-out (image-set ready, counter jobs) and canary rate tokens. It is not the ledger and not OpenSearch.

Namespaces: prefix stream and key names (`zte:`). Do not mix cache scratch keys with election streams. AOF + replica is required before any real election. At-least-once delivery plus command idempotency keys.

CQRS HTTP remains the command/query surface. A bus is for fan-out (image-set ready, counter jobs, GELF-adjacent hooks), not a second API. The port is `BusDriver` ([BusDriver.md](../contracts/drivers/BusDriver.md)). Default Null. Pytest never boots Redis.

## NATS (including JetStream)

**Pros**

- Built as a message plane: subjects, queue groups, request/reply. Fits "many services, one event name" without pretending to be a database.
- JetStream adds persistence, replay, and consumer acks when we need them; core NATS stays light for ephemeral fan-out.
- Horizontal clustering is the native story. WAN gateways exist if precinct mirrors are far from HQ.
- Clients in Go, Rust, C/C++, Python, JS, and Java are first-class. Matches the counter and harness language list.
- Operational mental model is "broker + streams," not "the Redis we also use for cache."

**Cons**

- Another piece of infrastructure beside OpenSearch. Redis may already be in a county stack; NATS often is not.
- JetStream is the durable story; accidental use of core NATS (fire-and-forget) can drop election-meaningful events.
- Stream retention and idempotency are ours to get right. NATS will not be the ledger.
- Fewer "every developer has used this" hours than Redis.

## Redis Streams

**Pros**

- Counties and vendors already run Redis. One process can cover cache, rate-limit tokens (canary), and streams.
- Streams give consumer groups, pending entries, and `XREADGROUP` replay. Good enough for job queues.
- Simple local Compose story. Operators debug with `redis-cli`.
- Python and JS client ecosystems are huge.

**Cons**

- Redis is an in-memory database used as a bus. Mixing cache keys, canary counters, and election jobs in one namespace is a classic foot-gun.
- Clustering and multi-AZ durability are historically sharper than NATS JetStream (slot migration, replication variants). A lost Redis is a lost queue unless AOF/replicas are boringly correct.
- Request/reply and subject wildcards are weaker than NATS. Fan-out topologies get ad hoc.
- C++/Rust clients exist but the gravity is cache, not a typed message fabric.
- Easy to accidentally treat Streams as a source of truth. It is not the ledger and not OpenSearch.

## Decision

Redis Streams. Counties already run Redis. The bus only wakes work after ledger/BB facts exist. If we later need subject routing across WAN precincts, that is a new Architect pass, not a silent NATS add.
