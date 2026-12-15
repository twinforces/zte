# BulletinBoardDriver

## Why

The public must see aggregates and commitments without querying the permissioned ledger. OpenSearch backs this port. It is not a source of roll truth.

## Contract

- Publish ERR-shaped aggregates, `ZTE.LastNameFrequencyReport`, `ZTE.FirstNameFrequencyReport`, image-set index, commitment ids.
- Every document has `as_of` (UTC).
- Read is public. Write is from CQRS handlers, not from scanners.

**Forbidden:** storing ordinary voter-ballot links; treating this store as the ledger.
