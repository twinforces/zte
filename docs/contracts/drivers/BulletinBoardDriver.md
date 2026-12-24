# BulletinBoardDriver

## Why

The public must see aggregates and commitments without querying the permissioned ledger. OpenSearch backs this port. It is not a source of roll truth.

## Contract

- Publish ERR-shaped aggregates, `ZTE.LastNameFrequencyReport`, `ZTE.FirstNameFrequencyReport`, image-set index, commitment ids.
- Every document has `as_of` (UTC).
- Read is public. Write is from CQRS handlers, not from scanners.

**Live:** OpenSearch index `zte-bulletin` (`services/bulletin-board/opensearch_board.py`). Harness: `MemoryBulletinBoard`. Grafana folder **ZTE** reads the same index. Capture `PublishImages` writes `ZTE.PublishedImageSet` (`published-images`). Public ordinary sheets are cleaned hashes; camera bytes are not this store. Audit `SubmitObserverReport` writes `ZTE.ObserverReportIndex` (`observer-index`) as precinct/party counts; full narratives stay off this store. `DrawRLASample` publishes `ZTE.RLASample` (`rla-sample`): public seed and sheet ids. Counting publishes `ZTE.CounterAgreement` and, when bits match, `ZTE.OccupancyWires`. A triple split publishes `ZTE.CounterDisagreement` and no wires. OccupancyDriver still reads counting, not this copy. RLA mismatch publishes `ZTE.RLADiscrepancy`. Split paper readers publish `ZTE.RLAPaperDisagreement`. Split write-in humans publish `ZTE.WriteInDisagreement`. `RecordVirtualShuffle` publishes `ZTE.VirtualShuffle`. `TriggerMulligan` publishes `ZTE.Mulligan`. A claimed RLA order that does not match the seed publishes `ZTE.RLASampleBias`. A stale `wires_sha256` publishes `ZTE.OccupancyTamper`. Dual-scan mismatch publishes `ZTE.ScanDisagreement` (hashes and pair id; no wire ballots, no camera bytes). Over-limit `VoterSheetJoin` publishes `ZTE.JoinThrottleEvent` (actor and count; not person or `U`).

Document ids are `DOC_IDS[@type]` plus `image_set_id` (or sample/crop id) when present, so two image sets do not overwrite. `ZTE.VirtualShuffle` also includes `counter_id`, so C++ and Go attestations do not clobber. `ZTE.RLADiscrepancy` and `ZTE.RLAPaperDisagreement` also include `ballot_id`, so two sheets in one sample do not clobber. `ZTE.Mulligan` also includes `recorded_at`, so two decisions on one set do not clobber. `latest(type)` is still the last write of that type.

Meters wrap the port as `publish.BulletinBoardDriver` / `latest.BulletinBoardDriver` (`ObservedBulletinBoard`). Document ids and image-set ids are not tags. Services install this via `observe_board`.

**Forbidden:** storing ordinary voter-ballot links; treating this store as the ledger.
