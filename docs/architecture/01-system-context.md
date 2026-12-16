# 01 — System context

## Why this shape

The system must remain correct when the jurisdiction's own staff, EMS vendor, or network operator is hostile. That forces a split: **permissioned facts** (who is on the roll, which images were committed) versus **public evidence** (cleaned images, canaries, aggregates) versus **independent interpretation** (triple counters that anyone can rerun).

```mermaid
flowchart TB
  subgraph people [People]
    Voter
    Official
    Observer
    Auditor
  end
  subgraph clients [Clients MVVM]
    Phone[Smartphone]
    Web[Web React Tailwind]
    Console[Official auditor console]
  end
  subgraph cqrs [CQRS JSON]
    Commands
    Queries
  end
  subgraph drivers [Driver ports]
    LedgerDriver
    ImagingDriver
    OracleDriver
    CounterDriver
    OccupancyDriver
    BulletinBoardDriver
    NotificationDriver
    ObjectStoreDriver
    ObservabilityDriver
  end
  subgraph stores [Stores]
    Fabric[Permissioned ledger Fabric first]
    Duck[DuckDB local file]
    OS[OpenSearch public BB]
    Bus[Redis Streams]
  end
  people --> clients
  clients --> cqrs
  cqrs --> drivers
  LedgerDriver --> Fabric
  ImagingDriver --> ObjectStoreDriver
  BulletinBoardDriver --> OS
  cqrs --> Duck
  cqrs --> Bus
```

## Pieces (design now, implement later)

**Registration / roll:** permissioned ledger (principle: ink double-entry; Fabric first because it exists), registration service (soft-delete, 3-of-5 endorsement), oracle adapters, precinct mirrors, personal-view (ordinary ACK vs canary), public last-name and first-name frequencies, precinct canary envelope, official PIV enrollment.

**Ballot production:** ballot designer (standard grid, registration marks, emoji sequences), printer plus just-in-time test-ballot injector, independent test-oracle services (commit/reveal).

**Capture:** image-only dual scanners, physical shuffler, image commitment publisher, stray-mark detector plus canonical replacement generator.

**Counting:** three counters, agreement/disagreement handler, public image publication (cleaned ordinary images + full canary/test images).

**Audit and operations:** dashboard, RLA sampler/expander, early public commitment publisher, mulligan hooks, observer/captain intake.

**Cross-cutting:** public bulletin board, notifications, synthetic data generators, red-team instrumented twins of every service, Python test harness (models, view-models, CQRS, end-to-end, Jepsen-style).

## What is not in this diagram

Physical paper, the shuffler, and dual hardware scanners are outside the software trust boundary. Software can only record what they emit.
