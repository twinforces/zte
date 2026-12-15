# 14 — Open questions

The skeleton is enough to refuse bad code. These decisions still change the first Implementer slices. Do not silently pick them inside a service.

Canonical **why** for locked picks: [CHOICES.md](CHOICES.md).

## Locked this round (see also 15–24 and CHOICES)

- Endorsement: 3-of-5, `m`/`n` as ledger data, gov is a permanent seat, withholding is an attack. [15-endorsement.md](15-endorsement.md)
- Counters: C++, Go, Rust. C++ LCD for hash + geometry only. [17-languages.md](17-languages.md)
- Mobile: native Swift / native Android. No RN, no Flutter.
- Hash: SHA-256 of stored file bytes.
- Cleaning: never destroy; public sees canonical filled-bubble images; originals permissioned; substitution recorded.
- Stray marks: outside selection regions, none allowed.
- Canary rate: `1 * party * hour` per precinct.
- License: MIT.
- Policy/fines/decoy ban: documented, not coded. [18-policy-out-of-band.md](18-policy-out-of-band.md)
- Bus: Redis Streams. [16-bus-nats-vs-redis.md](16-bus-nats-vs-redis.md)
- Dual-scan: Mark/No-Mark wire ballot, not pixels. [19-wire-ballot.md](19-wire-ballot.md)
- Fabric: first ledger impl because it exists; principle is ink double-entry. Jepsen on the port.
- Personal view: ordinary ACK only; canaries get the linkable view.
- Android UI: Kotlin.
- YAML: forests + aliases as relationships. Tools write pretty **flow** `{}` `[]` (2-space, wrap at 100); read all legal YAML. [20-yaml.md](20-yaml.md)
- Identity: UUIDv7 PKs; class + UUID is the pointer. [22-identity.md](22-identity.md)
- RLA `alpha`, endorsement SLA, mark-fill threshold: **governance knobs**. Start mark threshold at 10%; vote-for-1 uses most-filled box. [21-governance-knobs.md](21-governance-knobs.md)
- Canaries: party coupons (one key) plus virtual party **Patriots** (auto-sign). Citizen intent ahead, check-in day-of. [23-canary-oracle.md](23-canary-oracle.md)
- Local store: DuckDB file, not Postgres. [24-local-store.md](24-local-store.md)

## Still owed

1. **Tie epsilon** for vote-for-1 most-filled (start `0.02` until real ballots).
2. Fabric version pin (implementation detail; does not change `LedgerDriver`).
3. Example default SLA seconds and example `alpha` for the Python harness only (not production law).
4. Ballot-qualified `party_id` list is jurisdiction data (election definition), not a ZTE builtin.

## Explicitly out of scope for coding

- Kubernetes.
- XML interchange. Prefer pretty flow-style YAML on disk; compact JSON on the CQRS wire.
- Scanner-side contest totals.
- Direct electronic voting as ground truth (violates paper-as-truth).
- Hard-delete buttons. Hard erase is a bug. A real purge would be presidential / act-of-Congress class and is not a product feature.
