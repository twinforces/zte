# ZTE (Zero-Trust Election)

Paper is ground truth. The election office is a potentially toxic actor by default. Ordinary ballots stay secret. Scanners produce images only. Counting is separate and triple. Detection is enough: software names the cheat and the actors; a mulligan is a government decision; bad actors still pay.

Registration slice is in motion: CQRS HTTP, DuckDB ledger fake, public ACK web view, Fabric 2.5.16 pin. Print is IPP/AirPrint. Capture is eSCL/AirScan plus a lab PNG hopper. C++ / Go / Rust occupancy counters read the public fixture PNGs; counting maps those bits to NIST CVR/ERR hashes. Load-bearing counting, voter-list, and scanning HTTP is Go and Rust. Vote-for-1 is per-binary when geometry has `vote_for`. Read the docs and contracts before extending the roll.

## How to read this repo

1. [docs/GLOSSARY.md](docs/GLOSSARY.md) — plain words for **gate**, `U`, `WireBallot`, and the rest.
2. [docs/architecture/CHOICES.md](docs/architecture/CHOICES.md) — canonical list of intentional picks (DuckDB, Redis, YAML, languages, …) with why and what we refused.
3. [docs/architecture/00-invariants.md](docs/architecture/00-invariants.md) — locked rules. Do not violate them.
4. [docs/architecture/03-nist-cdf-profile.md](docs/architecture/03-nist-cdf-profile.md) — which NIST Voting CDF types we use, and which fields are forbidden on which ports.
5. [docs/contracts/](docs/contracts/) — driver ports, ZTE JSON Schema extensions, CQRS OpenAPI (REST + JSON only).
6. [docs/sequences/](docs/sequences/) — message flows. Start with [00](docs/sequences/00-overall-scan-count-canary-audit.mmd) Scan / Count / Canary / Audit, then [33](docs/architecture/33-stages.md).
7. [docs/architecture/14-open-questions.md](docs/architecture/14-open-questions.md) — remaining decisions.
8. Notes [15](docs/architecture/15-endorsement.md)–[33](docs/architecture/33-stages.md).
9. [docs/ORIGIN-PROMPT.md](docs/ORIGIN-PROMPT.md) — historical session prompt and leftover decisions. **Not the spec.**
10. [docs/sources/election-infrastructure-gist.md](docs/sources/election-infrastructure-gist.md) — prior public baseline (GitHub gist) the session distilled from. **Not the spec.**
11. [https://zero-trust-elections.grok.me](https://zero-trust-elections.grok.me) — rules and philosophy. **The Crypto Fairy** is the metaphor for behind-the-scenes who/what/where crypto. **Not the spec.**
12. [docs/RED_TEAM.md](docs/RED_TEAM.md) — known crowd-sourced and academic attacks already run. CLI / Ringmaster: do not treat as novel.
13. [docs/sources/REFERENCES.md](docs/sources/REFERENCES.md) — footnotes and official URLs for NIST SPs, VVSG, statutes, FIPS, RFCs, scanner specs.

Vendored, unmodified NIST JSON schemas live in [third_party/nist-cdf/](third_party/nist-cdf/NOTICE.md). Official publications and statutes: [docs/sources/REFERENCES.md](docs/sources/REFERENCES.md). XML is never on the ZTE wire. YAML is for human files only, compiled to JSON at ingest.

## Repository layout

What each top-level directory is for. Nested READMEs win on detail.

| Path | Contents |
|---|---|
| `clients/` | UIs. `web/` React ACK + `/official`. `ios/` SwiftUI Simulator screenshots (no App Store). `console/` notes. `mobile/` Android/Kotlin still later. |
| `docs/` | Spec, ops, hygiene, demo site. See table below. |
| `infra/` | Optional machines: Compose, native Fabric 2.5.16, native Grafana, GitHub Actions notes. |
| `scripts/` | `doctor.sh`, `bootstrap.sh`, `cxx.sh`, OpenAPI HTML generator, demo seed / ten-ballot / collator helpers. |
| `services/` | CQRS HTTP, drivers, counters, load cannon, auditor, TLS platform. See table below. |
| `tests/harness/` | Python pytest: contracts, attacks, Jepsen-on-the-port, polyglot occupancy, native HTTP. |
| `third_party/` | Vendored, unmodified: NIST CDF JSON, Unicode/CLDR bits, Elasticsearch name lists, public-domain lines. Notices stay intact. |
| `docker-compose.yml` | Optional Redis / OpenSearch / Grafana / Tempo. Not required to run CQRS. |
| `pyproject.toml` / `requirements.txt` | Python harness path and deps. |
| `LICENSE` | MIT. |

### `docs/`

| Path | Contents |
|---|---|
| `architecture/` | Locked notes `00`–`33`, `CHOICES.md`, invariants. Spec. |
| `contracts/` | Driver ports, `zte-extensions.json`, OpenAPI YAML, gRPC proto (second binding). |
| `sequences/` | Mermaid flows. |
| `ops/` | Bootstrap, ssl-platform, ledger-audit, tattle JSON. |
| `api/` | Generated OpenAPI HTML (`scripts/generate_api_docs.py`). Do not hand-edit. |
| `demo/` | GitHub Pages gallery, implementation.html, ten-ballot fixtures. |
| `sources/` | REFERENCES, gist snapshot. Not the spec. |
| `clients/` / `services/` | Narrative notes that pair with those trees. |
| `GLOSSARY.md` | Plain words for gate, `U`, `WireBallot`, and other tokens. |
| `CHANGELOG.md` / `RECENTGOALS.md` | Ringmaster hygiene. |
| `ORIGIN-PROMPT.md` | Historical prompt. Not the spec. |
| `RED_TEAM.md` | Known attacks. Not novel work. |

### `services/`

| Path | Contents |
|---|---|
| `registration/` | Voter-list CQRS. FastAPI prototype + `http-go/` + `http-rust/`. Python `fabric_ledger.py` is the lab LedgerDriver client. |
| `capture/` | Scanning CQRS (hopper, door logs, image pair). Prototype + Go/Rust HTTP. |
| `counting/` | Occupancy agree, virtual shuffle, counting CQRS. `agree/` and `shuffle/` CLIs in C++/Go/Rust. Prototype + Go/Rust HTTP. |
| `audit/` | Observer reports, RLA draw. Prototype + Go/Rust HTTP. |
| `counters/` | Occupancy CLIs (C++/Go/Rust). `boring-image-rectangles/` hashes files and copies gray rectangles; no mark classification. |
| `ballot-production/` | Layout, paginate, print lab (Python). |
| `bulletin-board/` | OpenSearch public copy driver. |
| `bus/` | Redis Streams `BusDriver`. |
| `cqrs-grpc/` | Optional gRPC binding over the same JSON body. |
| `ledger-audit/` | Go store-drift auditor (`zte-ledger-audit`). |
| `load/` | Go election-day load cannon (`zte-load`). Only language for load gen. |
| `observability/` | Timer (Go/Rust), ObservabilityDriver. |
| `ssl-platform/` | `zte-ssl-platform`: Go orchestrator + rustls sibling + OpenSSL probe + Wycheproof. |
| `notification/` | `NotificationDriver` (ACK-only stub). |
| `notifications/` | Placeholder; not implemented. |
| `oracle/` | `OracleDriver` (eligibility / test ballots stub). |
| `oracles/` | Placeholder adapters; not implemented. |
| `personal-view/` | ACK ViewModel (no PII). |

### `infra/`

| Path | Contents |
|---|---|
| `fabric/` | Pin 2.5.16. `native/fetch.sh` Darwin+Linux tarballs. Laptop Crypto Fairy, not election-night ink. |
| `grafana/native/` | Grafana without Docker. |
| `compose/` | Notes for the root Compose file. |
| `github-actions/` | What CI actually runs. |

### `clients/`

| Path | Contents |
|---|---|
| `web/` | Vite React: public ACK, official console. |
| `ios/` | SwiftUI Simulator ACK + public board. No App Store. `./scripts/ios_screenshots.sh`. |
| `console/` | Points at `/official`; no second app. |
| `mobile/` | Kotlin/Android later. No React Native. |

## Locked executive defaults

- Test harnesses: Python (Playwright bindings allowed). Many implementations of each component; protocols language-independent.
- Languages (first copies): C++ Boring Image Rectangles, Go, Rust, Python, JavaScript; Swift on iOS; Kotlin on Android. Triple counters start C++, Go, Rust.
- Web: React + Tailwind. Mobile: Swift iOS, Kotlin Android. No React Native. No Flutter.
- Local non-ledger DB: DuckDB (embedded file). Public bulletin board / search: OpenSearch (includes last-name and first-name frequencies). Ledger is Fabric, not SQL.
- Async bus: Redis Streams. CQRS: REST+JSON required; gRPC optional second binding (`docs/contracts/grpc/zte-cqrs.proto`).
- License: MIT.
- Command matrix: mostly one live key; 3-of-5 is versioned policy for remaining toxic cases; withholding a required co-signature is an attack. Precinct scope with `*` troubleshooters; `CompensateCommand` rollback. Canaries: precinct hourly envelope; page-id after commit.
- File identity: [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of bytes.
- Laptop: native binaries. Compose is optional (Docker is RAM-heavy on a laptop). Kubernetes is not a technical ban; it is slow and not on the precinct box.
- CI: GitHub Actions (`ubuntu-latest` builds C++/Go/Rust and runs `zte-ssl-platform`; live Fabric still skips). Logging: GELF to Graylog. Metrics: Micrometer/Dropwizard-style. Tracing: OpenTelemetry to Grafana Tempo.
- Time: UTC everywhere, [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) / [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html) on the wire.
- Official auth: [FIPS 201-3 PIV](https://doi.org/10.6028/NIST.FIPS.201-3) (YubiKey/CAC unlocks the key).

## Status

Public repo: https://github.com/twinforces/zte

New machine: `./scripts/doctor.sh` then `./scripts/bootstrap.sh` ([ops/bootstrap.md](docs/ops/bootstrap.md)). Run registration + tests: `pip install -r requirements.txt && pytest`. Occupancy counters: `./services/counters/cpp/build.sh`; `./services/counters/go/build.sh`; `./services/counters/rust/build.sh`. Native Fabric lab then ACK web: `./infra/fabric/native/up.sh` then `uvicorn app:app --app-dir services/registration` (defaults `ZTE_LEDGER=fabric`) then `npm install && npm run dev` in `clients/web`. Harness stays DuckDB. Public bulletin: `docker compose up -d` then `ZTE_OPENSEARCH_URL=http://127.0.0.1:9200`. Grafana `:3000` (Compose **or** `infra/grafana/native/up.sh`). Observability default is a Null driver (`ZTE_OTLP_URL` optional). Print paper: `ZTE_PRINT=cups`. Scan: `uvicorn app:app --app-dir services/capture --port 8001` with `ZTE_ESCL_URL`. **Demo** is web (`/` and `/official`) plus iOS Simulator stills (`./scripts/ios_screenshots.sh`, no App Store). Kotlin waits. Screenshot gallery: [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/) ([docs/demo/](docs/demo/)). Implementation in election order, plus cost lists: [implementation.html](https://twinforces.github.io/zte/implementation.html). Rules and philosophy: [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me).

Hygiene: [docs/RECENTGOALS.md](docs/RECENTGOALS.md), [docs/CHANGELOG.md](docs/CHANGELOG.md).

## What is built (by language)

Legend: **✅** built · **❌** not this language · **P** FastAPI original prototype (not election-night HTTP) · **lab** harness / mutation / adapter.

Load-bearing HTTP is Go and Rust with the same feature set. Python is tests, the leftover prototype, or lab. Swift iOS is Simulator screenshots only (no App Store). Kotlin is not started. Load cannon is Go only.

### Test

| Subsystem | C++ | Go | Rust | Python | JS | Swift | Kotlin |
|---|---|---|---|---|---|---|---|
| pytest / Playwright harness | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| Sample ballots from Lane County | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Sample voters from comics | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Virtual Lane election (skip scan) | ❌ | lab | lab | lab | ❌ | ❌ | ❌ |
| Virtual Lane plumbing (register / check-in) | lab | lab | lab | lab | ❌ | ❌ | ❌ |
| Felon oracle | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Geolocate oracle (PO-box residence) | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Occupancy / shuffle fixtures | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| Dual-scan / OpenCV / eSCL lab | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Occupancy-tamper mutation | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Load cannon (`zte-load`) | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Fabric `LedgerDriver` client | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Fabric chaincode (native lab) | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| TLS reject-invalid + Wycheproof | ❌ | ✅ | ✅ | OS OpenSSL | ❌ | ❌ | ❌ |

### Voter rolls

| Subsystem | C++ | Go | Rust | Python | JS | Swift | Kotlin |
|---|---|---|---|---|---|---|---|
| Registration CQRS HTTP | ❌ | ✅ | ✅ | P | ❌ | ❌ | ❌ |
| `RevokeHardwareKey` + revoked cache | ❌ | ✅ | ✅ | P | ❌ | ❌ | ❌ |
| Command×PIV meters | ❌ | ✅ | ✅ | P | ❌ | ❌ | ❌ |
| Web ACK / official console | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| iOS View (Simulator stills, no store) | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| Android View | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

### Ballot generation and printing

| Subsystem | C++ | Go | Rust | Python | JS | Swift | Kotlin |
|---|---|---|---|---|---|---|---|
| Layout / paginate / emoji / poison | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| IPP/AirPrint | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |

### Scanning and counting

| Subsystem | C++ | Go | Rust | Python | JS | Swift | Kotlin |
|---|---|---|---|---|---|---|---|
| Capture CQRS HTTP | ❌ | ✅ | ✅ | P | ❌ | ❌ | ❌ |
| eSCL / TWAIN / hopper / dual-scan | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Occupancy CLIs | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Boring Image Rectangles | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Agree / virtual shuffle CLIs | ✅ | ✅ | ✅ | lab | ❌ | ❌ | ❌ |
| Counting CQRS HTTP | ❌ | ✅ | ✅ | P | ❌ | ❌ | ❌ |
| Occupancy-tamper detect (SHA vs agreement) | ❌ | ❌ | ❌ | lab | ❌ | ❌ | ❌ |
| Audit CQRS (RLA, observers) | ❌ | ✅ | ✅ | P | ❌ | ❌ | ❌ |

### Monitoring / operations

| Subsystem | C++ | Go | Rust | Python | JS | Swift | Kotlin |
|---|---|---|---|---|---|---|---|
| Timer (Histogram+Meter, `error_rate`) | ❌ | ✅ | ✅ | ✅ harness | ❌ | ❌ | ❌ |
| Store-drift auditor | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| TLS platform (`zte-ssl-platform`) | ❌ | ✅ orch. | ✅ rustls | OpenSSL probe | ❌ | ❌ | ❌ |
| grafana-relay tattle | ❌ | ✅ (relay) | ❌ | ❌ | ❌ | ❌ | ❌ |
