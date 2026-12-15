# Canonical design choices (with why)

This is the posterity index. **Invariants** stay in [00-invariants.md](00-invariants.md). **Open items** stay in [14-open-questions.md](14-open-questions.md). This file records *what we deliberately picked*, *why*, and *what we refused*. Detail lives in the numbered notes.

If this list and a later commit disagree, the later architecture note plus git history win. Do not "fix" a rejected option back in because the original prompt still names it. Historical prompt: [ORIGIN-PROMPT.md](../ORIGIN-PROMPT.md) (not the spec).

## Ground truth and process

| Choice | Why | Refused | Note |
|---|---|---|---|
| Paper is ground truth | Digital artifacts are evidence about paper. A DRE total is not an election. | Direct electronic voting as ground truth | [00](00-invariants.md) |
| Election office is toxic by default | No role gets a correctness privilege. Office-issued canaries would be self-graded. | Trust the clerk; NGO as bless-gate | [02](02-trust-model.md), [23](23-canary-oracle.md) |
| Ordinary ballots stay secret | Only rate-limited canaries and identified test ballots are linkable. | Personal contest view for every voter | [11](11-clients-mvvm.md) |
| Soft-delete only (`valid=false` + who/when/why) | Hard erase is how evidence disappears. A real purge is presidential / act-of-Congress class, not a button. | GDPR-style hard-delete in product | [00](00-invariants.md) |
| Never destroy original images | Public ordinary images are canonical filled-bubble substitutions. Substitution is a recorded fact. Auditors see original + cleaned. | Silent crop; destroy after clean | [08](08-capture.md), [19](19-wire-ballot.md) |
| Stray marks outside selection regions: none allowed | Detection, not silent ignore. Marks live in ballot-definition boxes. | Crop and count | [00](00-invariants.md) |
| Scanners emit images only (PNG + device + UTC) | A scanner that tallies is a counter you cannot independently re-run. | Contest totals or CVR on the scanner | [08](08-capture.md) |
| Dual scan agrees on **vote boxes**, not pixels | Cameras disagree on dust. The election is mark / no-mark per region (`ZTE.WireBallot`). | Pixel identity; pick-one on mismatch | [19](19-wire-ballot.md) |
| Triple independent counters (C++, Go, Rust) | Three interpreters must not share a mark-reading library. Shared C++ LCD may hash and do geometry only. | One counter; shared classification lib | [09](09-counting.md), [17](17-languages.md) |
| Detection is enough | A detected attack triggers mulligan + double-cost fine. Software does not have to prove who first. | Silent continue until attribution | [00](00-invariants.md), [18](18-policy-out-of-band.md) |
| Test ballots via external oracles + physical shuffler | Scanners must not know which sheets are tests in advance. | Office-printed "test mode" | [07](07-ballot-production.md) |

## Data formats and identity

| Choice | Why | Refused | Note |
|---|---|---|---|
| NIST Voting CDF JSON (VRI, ERR v2, CVR, EEL, Ballot Definition) | US contests, geography, CVR, layout already modeled. Interop beats a private dialect. ZTE invariants are extensions, not forks of vendored files. | Invent our own election XML/JSON | [03](03-nist-cdf-profile.md) |
| CQRS REST + **compact JSON** on the wire | Commands vs queries. One OpenAPI; services are interchangeable. YAML is not an HTTP body. | XML, SOAP, YAML-on-REST | [04](04-cqrs.md) |
| Pretty **flow-style YAML** on disk (`{}` `[]`, 2-space, wrap at 100) | Forests (many roots), class tags, aliases as **graph pointers**. A DB can be a YAML file. Tools emit formatted flow, not one-liners or indent-only block. Read any legal YAML. | XML; JSON-only files; runtime tags (`!!python/object`) | [20](20-yaml.md) |
| UUIDv7 primary keys; unique pointer is **class + UUID** | Time-ordered, no central sequence. Same 128 bits under two classes are two objects. Mint before persist. | Serial ints; UUIDv4 default; DB-assigned ids | [22](22-identity.md) |
| SHA-256 of **stored file bytes** (lowercase hex) | Names the bytes in object storage. Distinct from object id. | MD5; hash of a canonicalized tree instead of the file | [00](00-invariants.md) |
| Time: UTC everywhere, ISO-8601 on the wire | One clock domain. No local-offset election facts. | County local time as stored truth | [00](00-invariants.md) |

## Stores and buses

| Choice | Why | Refused | Note |
|---|---|---|---|
| **DuckDB** (embedded file) for local non-ledger working sets | Permissioned truth is already on the ledger. A county-wide SQL server is extra ops and extra surface. Rebuild the file from ledger + object store if it dies. One writer per file. | Postgres as always-on local DB | [24](24-local-store.md) |
| **Hyperledger Fabric** as first ledger impl | The *principle* is append-only dual-control ink (double-entry). Fabric exists. Port is `LedgerDriver`. **Jepsen tests the port**, not the brand. | SQL as ledger; skip Jepsen | [05](05-drivers.md), [13](13-jepsen-ledger.md) |
| **OpenSearch** for public bulletin board / search | Continuous public aggregates and lastname frequencies. Not the permissioned ledger. | Putting public search on Fabric or DuckDB | [01](01-system-context.md) |
| **Redis Streams** for async fan-out | Counties already run Redis. One process covers cache, canary rate tokens, and job streams. CQRS HTTP remains the API. Prefix `zte:`. AOF + replica before a real election. | NATS / JetStream in the production stack; bus as second API | [16](16-bus-nats-vs-redis.md) |
| Narrow **drivers** for every external dep | Live, synthetic, and red-team twins share DTOs. Implementation of a CQRS API is indistinguishable from any other. | Calling Fabric/OpenSearch from Views | [05](05-drivers.md) |

## Languages and clients

| Choice | Why | Refused | Note |
|---|---|---|---|
| Preference: **C++ LCD, Go, Rust, Python, JavaScript**; Swift iOS | LCD for bit-identical hash/geometry. Counters must diverge on classification. Python for harness (Playwright allowed). JS for web View/VM. | One language everywhere | [17](17-languages.md) |
| Triple counters: **C++, Go, Rust** (that order) | Independent codebases on the same published image set. | Sharing a mark classifier | [17](17-languages.md) |
| Web: **React + Tailwind** | Matches the View layer we will test via ViewModels, not via CSS frameworks as business logic. | Electron wrapping RN | [11](11-clients-mvvm.md) |
| Mobile: **native Swift iOS, native Kotlin Android** | AI assist makes two native UIs cheaper than fighting a cross-compiled toolkit. Shared **contracts** and Python VM vectors, not a shared UI codebase. | React Native, Flutter | [17](17-languages.md) |
| M-V-VM; heavy Model and ViewModel tests | Election rules do not live in widgets. | Fat Views; RN "one codebase" | [11](11-clients-mvvm.md) |
| Ordinary personal view: **ACK only** | "You voted, we got it." Richer linkable view is canary-only by design. | Per-contest personal lookup for all voters | [11](11-clients-mvvm.md) |

## Endorsement, canaries, governance

| Choice | Why | Refused | Note |
|---|---|---|---|
| Endorsement **3-of-5**; gov is a permanent seat | 2-of-3 with required gov lets one party plus gov steamroll, or one withholder freeze. `m`/`n` are ledger data. | Compiled 2-of-3; timeout as yes; drop M to finish | [15](15-endorsement.md) |
| **Withholding is an attack** (public, timed) | Silence is not consent. SLA seconds are a knob. Status-quo / expand-N / freeze are outcomes. | Wait forever; treat missing sig as approval | [15](15-endorsement.md) |
| Canary mint rate **1 × party × hour** per precinct | Rate limit is the privacy budget. Includes virtual party Patriots. | Unlimited public page-id | [23](23-canary-oracle.md) |
| Party **coupons** (one hardware key) + **Patriots** auto-redeem in chaincode | Citizens should not need a party bless. Auto-sign is a rule, not a drawer key. Intent ahead, check-in day-of. Page-id **after** image commit. | NGO issuer; gov veto on redeem; office-printed canaries | [23](23-canary-oracle.md) |
| RLA `alpha`, endorsement SLA, mark-fill threshold: **governance knobs** | Political and empirical numbers must not hide in headers. Changing a knob is a 3-of-5 fact. | Compile `0.05` / 50% fill as law | [21](21-governance-knobs.md) |
| Start mark threshold **10%**; vote-for-1 **most filled** | Voter-intent generous (check, X, weak pencil). 50% throws those away. Dual-scan still compares bits, not percents. | 50% fill as default; silent pick on fill ties | [21](21-governance-knobs.md) |
| Policy, fines, decoy ban: **documented, not coded** | Software must not ship decoy features. Courts and statutes own penalties. | Encode double-cost fine as a payment API | [18](18-policy-out-of-band.md) |

## Ops, license, auth

| Choice | Why | Refused | Note |
|---|---|---|---|
| **MIT** | Public review of an election system should not trip on a copyleft maze. | Proprietary; delayed license | README |
| Docker Compose + plain Dockerfiles | Precinct laptop and developer harness. | Kubernetes in v1 | compose |
| GitHub Actions | Public CI on the public repo. | Private-only contract checks | `.github/workflows` |
| GELF → Graylog; Micrometer/Dropwizard-style metrics; OTel → Grafana Tempo | Every CQRS and driver boundary is observable. | Logs as the only audit | [12](12-observability.md) |
| Official auth: **YubiKey 5 FIPS** or equivalent FIDO2/PIV | Officials are not a password. | Shared clerk passwords | [00](00-invariants.md) |
| Assisted marking: observers from **both parties** | Process invariant; software still must not hide the path. | Unobserved assist | [00](00-invariants.md) |

## Explicitly not in the product

- Kubernetes.
- XML on the CQRS wire (NIST XSD is not an endpoint).
- Scanner-side contest totals.
- DRE as ground truth.
- Hard-delete buttons.
- React Native / Flutter.
- Postgres as the local store.
- NATS in the production bus.
- Language-runtime YAML tags.

## Still owed (not silent defaults)

See [14-open-questions.md](14-open-questions.md): vote-for-1 tie epsilon (example `0.02` until real ballots), Fabric version pin, harness-only example `alpha` / SLA, ballot-qualified `party_id` as jurisdiction data.
