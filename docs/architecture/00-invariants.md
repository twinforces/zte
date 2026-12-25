# 00 — Design invariants

These are load-bearing. A feature that violates one is a defect, not a product choice. Plain words for the tokens: [glossary](../GLOSSARY.md).

Stack and format picks (DuckDB, Redis, YAML, languages, Fabric, …) with **why** and refused alternatives: [CHOICES.md](CHOICES.md). External standards and statutes: [REFERENCES.md](../sources/REFERENCES.md).

## Trust and ground truth

- Zero-trust: the election office is a potentially toxic actor by default. No office role receives a "correctness" privilege.
- Paper is ground truth. Digital artifacts (images, commitments, CVRs, aggregates, ledger facts) are evidence about paper, not replacements for it.
- Ordinary voter ballots remain secret. Only rate-limited public canaries are linkable. Identified test ballots are retired. Mail vote selling is not a software fix. In-person outing after the fact needs voter→`U` and `U`→scan; **do not write that join to the ledger.** A replica has every fact. HTTP throttle is console detection, not chaincode.
- Soft-delete only: `valid=false` plus attribution (who, when, why). Hard erasure is forbidden on every port, including the ledger. A true byte-purge is not a feature; it would require a presidential / act-of-Congress class ceremony. Shipping an ordinary hard-delete is a bug.
- We never destroy evidence. Original marked ballot images stay in object storage (permissioned; the capture host is still a ballot box). Public ordinary images are **oriented camera rasters with overlay stripped** (`canonicalize_then_strip`). Dual-scan `WireBallot` is a commit **gate**, not the occupancy painted for counters. Auditors see original plus the stripped raster.
- Marks are allowed only inside ballot-definition selection regions. Anything outside those regions is a stray mark; **none are allowed** (detection, not silent crop).

## Capture and count

- Scanners produce images only: PNG + device id + UTC [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) timestamp. No tally, no NIST [CVR](https://doi.org/10.6028/NIST.SP.1500-103), no contest totals on the scanner.
- Dual independent scanners on **live ballots** are a **gate**: they must agree on **vote boxes**, not pixels, or the pair does not commit. Capture's `WireBallot` is not the canvass. Fill threshold (start 10%) and vote-for-1 most-filled are knobs. Tie epsilon is **half the fill threshold**. Disagreement is an event, not a silent pick-one. **Qualification** of a scanner vendor: 300 dpi optical floor, fiducial residual ≤ 2 px, box residual ≤ 1 px, published B/W, 1-pixel stretch grid plus a semantic glyph test. See [19-wire-ballot.md](19-wire-ballot.md) and [21-governance-knobs.md](21-governance-knobs.md).
- Counting is separate from capture and is triple: at least three independent implementations of `CounterDriver` (first copies: C++, Go, Rust) **emit** `WireBallot` from oriented, overlay-stripped camera PNGs. Public validation suite is occupancy **fixtures**. Boring Image Rectangles (C++) may hash stored files and compute geometry only; it must not classify marks or decode JPEG. More languages are welcome. Any qualifying sheet-fed scanner may image.
- Precinct close reconciles **door count ≈ physical paper ≈ processed sheet count**, not scanner contest totals. **1 person = 1 successful vote**; voids, spoils, walk-aways, and held provisionals are attributed logs. **In-person overrides mail** on `person_id`; a second sheet with the same `U` is stuffing. [29-ballot-reconciliation.md](29-ballot-reconciliation.md).
- Test ballots are injected via external oracles plus a **physical** shuffler so scanners cannot distinguish them in advance. Lab tests may permute PNG feed order. Virtual shufflers of **committed** images run at count, one attested seed per CounterDriver. [26-shufflers.md](26-shufflers.md).

## Detection and process

- Detection is enough. Software publishes the detection and who is on the hook. A **mulligan is a government decision** (race may not matter, error may be small, they may save the money). Bad actors still pay. The system is not required to prove who before shouting, and not required to auto-void the contest.
- Assisted marking is already law ([VRA §208](https://www.law.cornell.edu/uscode/text/52/10508): voter-chosen assistant) and gist (both-party observers; ledger log). Software records. Do not invent a booth protocol.
- Decoy campaign materials are illegal under severe penalty (policy invariant; the software still must not provide decoy features). Official emoji sequences are required when names in a contest are similar: party + candidate + uniqueness from a **distinctive allow-list**. Distinct names may omit them. The ballot creator rejects missing sequences on similar-name pairs, and lookalikes or off-list glyphs when sequences exist. [28-emoji-sequences.md](28-emoji-sequences.md).

## Architecture defaults

- CQRS is language-independent. **REST + compact JSON** is the required public binding. gRPC is an optional second binding of the same names, not a replacement. No XML on the backbone. On disk, pretty **flow-style** YAML (`{}` `[]`, 2-space indent, wrap at 100 columns) with aliases as relationships. See [04-cqrs.md](04-cqrs.md) and [20-yaml.md](20-yaml.md). Any implementation of a CQRS API is indistinguishable from any other behind the same contract.
- **Every Command is a transaction.** Preflight, then all side effects or none. The UI cannot sequence POSTs. Failure is withhold, not hard-delete. `SubmitElectionDefinition` is the multi-object case of the same rule.
- Ledger primary keys are **[UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-7)**. The unique pointer is **class + UUID**. **Ballot sheet `U` is random [UUIDv4](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-4)** — v7 would timestamp the paper. Issued QR is a **signature over that U** (plus page and style), not a UUIDv7. See [22-identity.md](22-identity.md).
- Async bus: Redis Streams. Not NATS. Not the ledger.
- Local non-ledger store: **DuckDB** (embedded file). Not Postgres. Rebuild from ledger if the file dies. See [24-local-store.md](24-local-store.md).
- Permissioned ledger **principle** is append-only dual-control ink (double-entry). Hyperledger Fabric is the first implementation because it exists. The port is `LedgerDriver`; Jepsen tests the port, not the brand. In theory any crypto ledger can sit behind that port; the ink is the thing, not the brand details. We do not tally on a public chain, hide election facts in zk amounts, or treat a council or HBAR as 3-of-5. MSP/TLS on a laptop is **Crypto Fairy** plumbing (who/what/where). It does not replace paper, 3-of-5, PIV, observers, or door≈paper. A completed handshake is not proof the library checked signatures; run [31](31-ssl-platform.md) on the host. World state is a cache; uncommanded keys are DETECTED ([30-ledger-audit.md](30-ledger-audit.md)). Public metaphor: [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me). Hedera/Hashgraph is a DLT product (public Hedera + private HashSphere), not this port.
- Content hashes are [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of the stored file bytes, lowercase hex.
- Command authorization is a published matrix (role × command × precinct scope × status × live/pending/provisional). Dual Go/Rust refuse the same matrix ([command-matrix.json](../contracts/command-matrix.json), `GET /queries/CommandMatrix`). Most commands are one live enrolled key. Remaining toxic roll and knob cases wait for versioned `EndorsementPolicy` `m`/`n`. Government is a seat we cannot drop. Withholding a required co-signature is an attack channel (public, timed). Precinct scope is enforced in the service (`*` for troubleshooters); `CompensateCommand` is append-only rollback. See [15-endorsement.md](15-endorsement.md). Election definition (contests, options) is a government clerk task, not pending m-of-n.
- Ballot layout always paginates: pack as many races as will fit on a letter sheet (left column, then right, then the next face). Clerk hints (`break_before`, `column_break`, `keep_together`, `group`, `divider_after`) are per ballot style (this slice: precinct), with catalog defaults on the contest. Print caches the style page and overlays `U`. See [07-ballot-production.md](07-ballot-production.md).
- Write-in regions are occupancy boxes (`mark` = occupied). Handwriting is a later human crop, not optical character recognition, and is not on the public wire ballot. See [09-counting.md](09-counting.md).
- Canaries: walk-up at the precinct; staff meter with a **physical hourly envelope** of slips. Slip is one QR (`C`). Claim stores `SHA-256(C || U)`, not `U`. Public page after image commit only. Speech-vs-paper mismatch is a spoiled canary; paper wins. See [23-canary-oracle.md](23-canary-oracle.md).
- Mobile clients are fully native (Swift iOS, **Kotlin** Android). No React Native. No Flutter. No DRE as ground truth.
- Personal view for ordinary voters is a **you voted, we got it** ACK only. Richer personal view is for **canaries** (rate-limited, linkable by design).
- Every external dependency sits behind a narrow driver. Tests may swap a fake. Do not invent a product "synthetic generator" or a per-service red-team catalog as table stake.
- Public aggregates plus **last-name and first-name frequencies** are continuously visible on the public bulletin board (OpenSearch) and in client apps. Last name is a loose ethnicity proxy; first name is a loose sex proxy. Counts only, not a census. That store is not the permissioned ledger.
- Official actions are signed by a **[FIPS 201-3](https://doi.org/10.6028/NIST.FIPS.201-3) PIV** credential. Prefer NSA-evaluated / DoD-approved hardware. A YubiKey (or CAC-class card) only **unlocks** that key (PIN/biometric). Fabric MSP is the same idea on the ledger adapter, not a special pairing. See [25-auth-piv.md](25-auth-piv.md).
- Time is UTC everywhere; [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) / [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html) on the wire.
- A ledger driver is not accepted until a Jepsen-style suite passes (concurrent soft-deletes, partitions, crashes, clock skew). See [13-jepsen-ledger.md](13-jepsen-ledger.md).

## Sources

Catalog of NIST SPs, VVSG, VRA/HAVA, FIPS, RFCs: [REFERENCES.md](../sources/REFERENCES.md).
