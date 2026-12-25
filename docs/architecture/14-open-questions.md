# 14 — Open questions

The skeleton is enough to refuse bad code. These decisions still change the first Implementer slices. Do not silently pick them inside a service.

Canonical **why** for locked picks: [CHOICES.md](CHOICES.md). External citations: [REFERENCES.md](../sources/REFERENCES.md).

## Locked this round (see also 15–24 and CHOICES)

- Command matrix (role × command × precinct scope × status × live/pending/provisional); mostly one live key; 3-of-5 as versioned `m`/`n` for remaining toxic cases; gov is a permanent seat; withholding a required co-signature is an attack; precinct `*` plus `CompensateCommand`. [15-endorsement.md](15-endorsement.md)
- Counters: many implementations; first copies C++, Go, Rust. Boring Image Rectangles for hash + geometry only. Not JPEG decode. [17-languages.md](17-languages.md)
- Mobile: native Swift / native Android. No RN, no Flutter. **Demo is web-only** until a later native slice.
- Hash: [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of stored file bytes.
- Cleaning: never destroy; public sees canonical filled-bubble images; originals permissioned; substitution recorded.
- Stray marks: outside selection regions, none allowed.
- Canary meter: physical hourly envelope at the precinct (size may still start `1 * party * hour` of slips).
- License: MIT.
- Policy/fines/decoy ban: documented, not coded. [18-policy-out-of-band.md](18-policy-out-of-band.md)
- Bus: Redis Streams. [16-bus-nats-vs-redis.md](16-bus-nats-vs-redis.md)
- Dual-scan live: Mark/No-Mark wire ballot. Vendor qualification floor: 300 dpi, 2 px / 1 px residuals, 1-pixel stretch grid. [19-wire-ballot.md](19-wire-ballot.md)
- Fabric: first ledger impl because it exists; principle is ink double-entry. Jepsen on the port.
- Personal view: ordinary ACK only; canaries get the linkable view.
- Android UI: Kotlin.
- YAML: forests + aliases as relationships. Tools write pretty **flow** `{}` `[]` (2-space, wrap at 100); read all legal YAML. [20-yaml.md](20-yaml.md)
- Identity: [UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-7) ledger PKs; class + UUID is the pointer. Ballot sheet `U` is random [UUIDv4](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-4) (v7 timestamps the paper). Optional checksum `E`+`U` (default off). [22-identity.md](22-identity.md)
- Government decision list: [27-government-decisions.md](27-government-decisions.md).
- RLA `alpha`, endorsement SLA, mark-fill threshold: **governance knobs**. Start mark threshold at 10%; vote-for-1 uses most-filled box; tie epsilon is half the threshold. [21-governance-knobs.md](21-governance-knobs.md)
- Canaries: walk-up; staff envelope; page-id after commit; paper wins spoilers. [23-canary-oracle.md](23-canary-oracle.md)
- Local store: DuckDB file, not Postgres. [24-local-store.md](24-local-store.md)
- Official keys: [FIPS 201-3](https://doi.org/10.6028/NIST.FIPS.201-3) PIV; token only unlocks. [25-auth-piv.md](25-auth-piv.md)
- Public first-name and last-name frequencies (loose sex / ethnicity proxies).
- CQRS: REST+JSON required; gRPC optional second binding. [04-cqrs.md](04-cqrs.md)
- Mulligan is government; detection still publishes; bad actors pay. [10-audit-ops.md](10-audit-ops.md)
- Physical shuffler at capture; lab PNG feeder for tests; virtual shuffler at count. [26-shufflers.md](26-shufflers.md)
- Emoji sequences: party slot, candidate slot, uniqueness slots; **official distinctive allow-list**; designer rejects lookalikes. [28-emoji-sequences.md](28-emoji-sequences.md)
- Ballot reconciliation: EAC sheet inventory; **1 person = 1 successful vote** with logs for voids/spoils/walk-aways/provisionals; **in-person overrides mail** (`ReconcileAbsentee`); three-way close does not use scanner public count. [29-ballot-reconciliation.md](29-ballot-reconciliation.md)
- Ledger audit: command×PIV meters; `zte-ledger-audit`; tattle after Grafana. [30-ledger-audit.md](30-ledger-audit.md)
- Platform TLS: `zte-ssl-platform` — invalid signatures must fail on the host. [31-ssl-platform.md](31-ssl-platform.md)
- Jepsen first slice: laptop nemesis against `LedgerDriver`. Extra Fabric/DuckDB folders are not partitions. [13-jepsen-ledger.md](13-jepsen-ledger.md)
- Observability: `ObservabilityDriver`, default Null sink. Grafana native or Compose. OTLP optional. Command×PIV `by_actor`; store-drift auditor. [12-observability.md](12-observability.md), [30-ledger-audit.md](30-ledger-audit.md)

## Still owed (must not be silent service defaults)

1. Fabric version pin: **2.5.16** (2.5 LTS). [infra/fabric/VERSION](../../infra/fabric/VERSION). Does not change `LedgerDriver`.
2. **Red-team unit tests:** registration [test_registration_attacks.py](../../tests/harness/test_registration_attacks.py); capture [test_capture_attacks.py](../../tests/harness/test_capture_attacks.py); count-triple occupancy [test_count_triple.py](../../tests/harness/test_count_triple.py); CVR/ERR hashes [test_nist_cvr.py](../../tests/harness/test_nist_cvr.py). Designer emoji reject uses the sloppy one-per-Unicode-group rule ([28](28-emoji-sequences.md)). IRL shirt / sole-office are not software tests.
3. Exact members of the official emoji allow-list: **jurisdiction publishes**. Sloppy default construction is **one glyph per Unicode emoji group**. Example list is not the law. A tighter lookalike **metric** can wait.
4. **Platform passkeys** (phone/browser keys sites push): placeholder **stub** binds `credential_id` to an enrolled seat. Signatures are **not** verified. [25-auth-piv.md](25-auth-piv.md). Not voter login. Does not replace PIV for writers. `/official` still has a seat-id dropdown plus a disclaimer banner.

Vote-for-1 **tie epsilon is locked:** `0.5 * mark_fill_threshold` ([21](21-governance-knobs.md)).

**Later slice (not this demo):** native Swift/Kotlin ACK apps. Demo is web-only (`/` and `/official`).

**Ballot layout:** list → standard grid is locked ([07](07-ballot-production.md)). **Always paginate:** pack races onto each letter sheet, then continue. Contest membership and layout hints are **per precinct style**. Exact mm and typeface remain public knobs, not a silent Chromium pick. A later slice may let several precincts share one style id. **Sheet identity** (Official ballot / county / date) is required; how much extra legal text lives in that strip waits on a ClearVote specimen, not on a guess that bulk is waste.

**Capture slice (this repo):** [eSCL](https://mopria.org/mopria-escl-specification) / AirScan `ImagingDriver`, IPP/AirPrint `PrintDriver`, and `CommitImagePair` dual-scan on vote boxes. Canary reveal waits on that pair via `NoteImageCommitment` (`ZTE_REG`). [TWAIN Direct](https://twaindirect.org/) (`ZTE_TWAIN_URL`) and IPP Scan ([PWG 5100.17](https://ftp.pwg.org/pub/pwg/candidates/cs-ippscan10-20140918-5100.17.pdf), `ZTE_IPP_SCAN_URL`) are ImagingDriver twins. Pytest never needs a box. Two-point fiducial similarity and style-page correlation are in `orient.canonicalize_png` (corners first, then text-patch + ECC against `cached_style_page`, overlay/ovals/write-ins/corners masked). A three-point full affine is not needed on a flat platen. `CommitImagePair` already stores `canonicalize_then_strip` as `ZTE.ImageSubstitution` (dual-scan is a gate). Two-pass print walk is `compose_print_layers` (pytest, digital first). Kitchen-table ten-ballot protocol: [TEN_BALLOT.md](../demo/TEN_BALLOT.md). Ballot accounting vs vendor close tapes: [29](29-ballot-reconciliation.md). [08](08-capture.md).

**Counting slice (this repo):** C++ / Go / Rust occupancy counters must match `fixture_suite` mark/no-mark bits with independent classifiers (not Python `wire_read`). Occupancy agreement is `compare_occupancy`; NIST hashes are `nist_out.counter_report`. Vote-for-1 is per-binary when `vote_for` is on the geometry. Occupied write-in ovals crop `WriteInBox` for humans on a pre-registered list (`writein.py`). Do not read handwriting in software. RLA paper comparison looks up agreed occupancy through `OccupancyDriver`; it does not accept a clerk CVR body. [09](09-counting.md) [10](10-audit-ops.md).

## Not product work (answered)

- **Endorsement:** co-signature of a ledger mutation. [15](15-endorsement.md).
- **`party_id` list:** ballot-qualified parties in **this** election definition (who gets a line, canary density). Not a ZTE builtin party table. [27](27-government-decisions.md).
- **Freeze cutoff:** legislative, negotiated with counties. As short as 7 days with good rolls + [HAVA provisionals](https://www.law.cornell.edu/uscode/text/52/21082); longer if we need time to notice a hacked registration dump. [06](06-registration.md).
- **Operator knobs** (`alpha`, SLA, fill threshold): public on the bulletin board. Python harness copies them; it does not own them.
- **Precinct-mirror WAN:** operational (sneakernet, internet, or Fabric). [06](06-registration.md).
- **Notifications:** mobile OS notification APIs. `NotificationDriver` is a thin wrap. ACK payloads only.
- **Synthetics / extra observer bodies:** leftover ORIGIN-PROMPT nouns. Synthetics = fake data in tests. Observer bodies = extra schema beyond `SubmitObserverReport`. Not table stake.
- **Attack catalog:** known scenarios live in [RED_TEAM.md](../RED_TEAM.md). That is not a per-service fault-injection product.
- **Assisted marking:** already law and gist. Do not invent. [10](10-audit-ops.md).
- **Kubernetes:** not a technical veto except it is slow. Docker on a laptop is memory thrash, so the lab is native (Compose optional). k8s is not on the precinct box and not v1. A funded observer/bulletin cloud may use it. Not a clerk control plane. [CHOICES](CHOICES.md).

## Explicitly out of scope for coding

- XML interchange. Prefer pretty flow-style YAML on disk; compact JSON on the required CQRS binding.
- Scanner-side contest totals.
- Direct electronic voting as ground truth (violates paper-as-truth).
- Optical character recognition of write-in names.
- Hard-delete buttons. Hard erase is a bug. A real purge would be presidential / act-of-Congress class and is not a product feature.
