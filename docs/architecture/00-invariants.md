# 00 — Design invariants

These are load-bearing. A feature that violates one is a defect, not a product choice.

Stack and format picks (DuckDB, Redis, YAML, languages, Fabric, …) with **why** and refused alternatives: [CHOICES.md](CHOICES.md).

## Trust and ground truth

- Zero-trust: the election office is a potentially toxic actor by default. No office role receives a "correctness" privilege.
- Paper is ground truth. Digital artifacts (images, commitments, CVRs, aggregates, ledger facts) are evidence about paper, not replacements for it.
- Ordinary voter ballots remain secret. Only rate-limited public canaries and identified test ballots are linkable to an identity or an oracle id.
- Soft-delete only: `valid=false` plus attribution (who, when, why). Hard erasure is forbidden on every port, including the ledger. A true byte-purge is not a feature; it would require a presidential / act-of-Congress class ceremony. Shipping an ordinary hard-delete is a bug.
- We never destroy evidence. Original marked ballot images stay in object storage. Public ordinary images are canonical substitutions (pure filled bubbles). The substitution is a recorded fact. Auditors see original plus cleaned and judge whether cleaning was appropriate.
- Marks are allowed only inside ballot-definition selection regions. Anything outside those regions is a stray mark; **none are allowed** (detection, not silent crop).

## Capture and count

- Scanners produce images only: PNG + device id + UTC ISO-8601 timestamp. No tally, no NIST CVR, no contest totals on the scanner.
- Dual independent scanners must agree on **vote boxes**, not pixels: each side yields a `ZTE.WireBallot`. Fill threshold and vote-for-1 "most filled" are knobs (start threshold at 10%). Disagreement is an event, not a silent pick-one. See [19-wire-ballot.md](19-wire-ballot.md) and [21-governance-knobs.md](21-governance-knobs.md).
- Counting is separate from capture and is triple: three independent implementations of `CounterDriver` (C++, Go, Rust), public validation suite. Shared C++ LCD may hash files and compute geometry only, never classify marks.
- Test ballots are injected via external oracles plus a physical shuffler so scanners cannot distinguish them in advance.

## Detection and process

- Detection is enough. A detected attack triggers a mulligan and a double-cost fine. The system is not required to "prove who" before stopping the election.
- Assisted marking requires observers from both parties.
- Decoy campaign materials are illegal under severe penalty (policy invariant; the software still must not provide decoy features).

## Architecture defaults

- CQRS over REST + JSON only (JSON on the wire is compact). No XML on the backbone. On disk, pretty **flow-style** YAML (`{}` `[]`, 2-space indent, wrap at 100 columns) with aliases as relationships. See [20-yaml.md](20-yaml.md). Any implementation of a CQRS API is indistinguishable from any other behind the same OpenAPI.
- Primary keys are **UUIDv7**. The unique pointer is **class + UUID**. See [22-identity.md](22-identity.md).
- Async bus: Redis Streams. Not NATS. Not the ledger.
- Local non-ledger store: **DuckDB** (embedded file). Not Postgres. Rebuild from ledger if the file dies. See [24-local-store.md](24-local-store.md).
- Permissioned ledger **principle** is append-only dual-control ink (double-entry). Hyperledger Fabric is the first implementation because it exists. The port is `LedgerDriver`; Jepsen tests the port, not the brand.
- Content hashes are SHA-256 of the stored file bytes, lowercase hex.
- Roll mutations default to 3-of-5 endorsement. Government is a seat we cannot drop. Withholding a signature is an attack channel (public, timed). See [15-endorsement.md](15-endorsement.md).
- Canaries: 3-of-5 **mints** coupons (`1 * party * hour` per precinct, including virtual party **Patriots**). A real party redeems with **one** hardware key. Patriots auto-redeem in chaincode when a prior intent checks in. No NGO, no gov veto on redeem. Page-id after image commit only. See [23-canary-oracle.md](23-canary-oracle.md).
- Mobile clients are fully native (Swift iOS, **Kotlin** Android). No React Native. No Flutter. No DRE as ground truth.
- Personal view for ordinary voters is a **you voted, we got it** ACK only. Richer personal view is for **canaries** (rate-limited, linkable by design).
- Every external dependency sits behind a narrow driver. Live, synthetic, and red-team implementations share DTOs.
- Public aggregates and lastname frequencies are continuously visible on the public bulletin board (OpenSearch). That store is not the permissioned ledger.
- Official actions authenticate with YubiKey 5 FIPS or equivalent FIDO2/PIV.
- Time is UTC everywhere; ISO-8601 on the wire.
- A ledger driver is not accepted until a Jepsen-style suite passes (concurrent soft-deletes, partitions, crashes, clock skew). See [13-jepsen-ledger.md](13-jepsen-ledger.md).
