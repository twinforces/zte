# OccupancyDriver

## Why

RLA judges paper against occupancy the three counters already agreed. A clerk body on `RecordRLAComparison` is the biased-interpretation attack. Audit must not keep a private copy of those bits unless tests inject one.

## Contract

- `agreement_status(image_set_id)` → `agreed` / `disagreed` / missing.
- `agreed_wire(image_set_id, ballot_id)` → one `ZTE.WireBallot` or none.
- `agreed_wires(image_set_id)` → the agreed list or none.

**Harness:** `MemoryOccupancy` (counting writes `put_agreed` / `put_disagreed`). Pytest may share that object.

**Live:** `HttpOccupancyDriver` `GET /queries/OccupancyWires` on counting (`ZTE_COUNTING_URL`). Unset stays memory. 409 `counter_disagreement` is disagreed. 409 `no_agreed_occupancy` is missing. A `wires_sha256` that does not match the wires is `tampered` (409 `occupancy_tamper`).

`ZTE.OccupancyWires` carries `wires_sha256`: SHA-256 of canonical JSON of the wires sorted by `ballot_id`. A restack is not DETECTED. A mark rewrite is.

Meters wrap the port as `agreement_status.OccupancyDriver` / `agreed_wire.OccupancyDriver` / `agreed_wires.OccupancyDriver` / `put_agreed.OccupancyDriver` / `put_disagreed.OccupancyDriver` (`ObservedOccupancyDriver`). Ballot ids and image-set ids are not tags.

**Forbidden:** accepting occupancy bits on the RLA command body; treating the bulletin as the only occupancy source; OCR of handwriting.
