# 05 — Driver ports

## Why

Imaging, ledger, oracles, counters, notifications, and object storage will change. The rest of the system must not. A driver is a narrow interface. Live Fabric, a Postgres fake, and a red-team partition injector all implement `LedgerDriver` with the same JSON DTOs.

Details: [docs/contracts/drivers/](../contracts/drivers/).

## Ports

- **ImagingDriver:** `emit_image` -> PNG bytes + `device_id` + `captured_at`. No totals. Dual physical scanners are two instances; agreement is not this port.
- **LedgerDriver:** append facts; `soft_delete` with attribution; endorsement metadata. No hard delete method exists.
- **OracleDriver:** eligibility, aliveness, canary rate-limit, test-ballot commit/reveal. Reveal after shuffle and image commitment.
- **CounterDriver:** image set id in; NIST CVR report + ERR-shaped contest results + interpretation log hash out. Three implementations required.
- **BulletinBoardDriver:** public ERR aggregates, lastname frequencies, image-set index. Backed by OpenSearch. Not the ledger.
- **ObjectStoreDriver:** PNG and other blobs by content hash.
- **NotificationDriver:** out-of-band ACKs (participation, provisional). Never includes ordinary ballot content.

## Indistinguishability

CQRS handlers talk only to ports. Tests swap implementations without changing handlers. If a handler imports Fabric or OpenSearch clients directly, that is an architecture defect.
