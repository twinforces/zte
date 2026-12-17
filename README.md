# ZTE (Zero-Trust Election)

Paper is ground truth. The election office is a potentially toxic actor by default. Ordinary ballots stay secret. Scanners produce images only. Counting is separate and triple. Detection is enough: software names the cheat and the actors; a mulligan is a government decision; bad actors still pay.

Registration slice is in motion: CQRS HTTP, DuckDB ledger fake, public ACK web view, Fabric 2.5.16 pin. Print is IPP/AirPrint. Capture is eSCL/AirScan plus a lab PNG hopper. C++ / Go / Rust occupancy counters read the public fixture PNGs; counting maps those bits to NIST CVR/ERR hashes. Load-bearing counting, voter-list, and scanning HTTP is Go and Rust. Vote-for-1 is per-binary when geometry has `vote_for`. Read the docs and contracts before extending the roll.

## How to read this repo

1. [docs/architecture/CHOICES.md](docs/architecture/CHOICES.md) — canonical list of intentional picks (DuckDB, Redis, YAML, languages, …) with why and what we refused.
2. [docs/architecture/00-invariants.md](docs/architecture/00-invariants.md) — locked rules. Do not violate them.
3. [docs/architecture/03-nist-cdf-profile.md](docs/architecture/03-nist-cdf-profile.md) — which NIST Voting CDF types we use, and which fields are forbidden on which ports.
4. [docs/contracts/](docs/contracts/) — driver ports, ZTE JSON Schema extensions, CQRS OpenAPI (REST + JSON only).
5. [docs/sequences/](docs/sequences/) — message flows.
6. [docs/architecture/14-open-questions.md](docs/architecture/14-open-questions.md) — remaining decisions.
7. Notes [15](docs/architecture/15-endorsement.md)–[31](docs/architecture/31-ssl-platform.md).
8. [docs/ORIGIN-PROMPT.md](docs/ORIGIN-PROMPT.md) — historical session prompt and leftover decisions. **Not the spec.**
9. [docs/sources/election-infrastructure-gist.md](docs/sources/election-infrastructure-gist.md) — prior public baseline (GitHub gist) the session distilled from. **Not the spec.**
10. [https://zero-trust-elections.grok.me](https://zero-trust-elections.grok.me) — public jobs/paper offer. **The Crypto Fairy** is the metaphor for behind-the-scenes who/what/where crypto. **Not the spec.**
11. [docs/RED_TEAM.md](docs/RED_TEAM.md) — known crowd-sourced and academic attacks already run. CLI / Ringmaster: do not treat as novel.
12. [docs/sources/REFERENCES.md](docs/sources/REFERENCES.md) — footnotes and official URLs for NIST SPs, VVSG, statutes, FIPS, RFCs, scanner specs.

Vendored, unmodified NIST JSON schemas live in [third_party/nist-cdf/](third_party/nist-cdf/NOTICE.md). Official publications and statutes: [docs/sources/REFERENCES.md](docs/sources/REFERENCES.md). XML is never on the ZTE wire. YAML is for human files only, compiled to JSON at ingest.

## Locked executive defaults

- Test harnesses: Python (Playwright bindings allowed). Many implementations of each component; protocols language-independent.
- Languages (first copies): C++ Boring Image Rectangles, Go, Rust, Python, JavaScript; Swift on iOS; Kotlin on Android. Triple counters start C++, Go, Rust.
- Web: React + Tailwind. Mobile: Swift iOS, Kotlin Android. No React Native. No Flutter.
- Local non-ledger DB: DuckDB (embedded file). Public bulletin board / search: OpenSearch (includes last-name and first-name frequencies). Ledger is Fabric, not SQL.
- Async bus: Redis Streams. CQRS: REST+JSON required; gRPC optional second binding (`docs/contracts/grpc/zte-cqrs.proto`).
- License: MIT.
- Endorsement: 3-of-5; withholding is an attack. Canaries: precinct hourly envelope; page-id after commit.
- File identity: [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of bytes.
- Containers: Docker Compose + plain Dockerfiles. No Kubernetes.
- CI: GitHub Actions. Logging: GELF to Graylog. Metrics: Micrometer/Dropwizard-style. Tracing: OpenTelemetry to Grafana Tempo.
- Time: UTC everywhere, [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) / [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html) on the wire.
- Official auth: [FIPS 201-3 PIV](https://doi.org/10.6028/NIST.FIPS.201-3) (YubiKey/CAC unlocks the key).

## Status

Public repo: https://github.com/twinforces/zte

New machine: `./scripts/doctor.sh` then `./scripts/bootstrap.sh` ([ops/bootstrap.md](docs/ops/bootstrap.md)). Run registration + tests: `pip install -r requirements.txt && pytest`. Occupancy counters: `./services/counters/cpp/build.sh`; `./services/counters/go/build.sh`; `./services/counters/rust/build.sh`. Native Fabric lab then ACK web: `./infra/fabric/native/up.sh` then `uvicorn app:app --app-dir services/registration` (defaults `ZTE_LEDGER=fabric`) then `npm install && npm run dev` in `clients/web`. Harness stays DuckDB. Public bulletin: `docker compose up -d` then `ZTE_OPENSEARCH_URL=http://127.0.0.1:9200`. Grafana `:3000` (Compose **or** `infra/grafana/native/up.sh`). Observability default is a Null driver (`ZTE_OTLP_URL` optional). Print paper: `ZTE_PRINT=cups`. Scan: `uvicorn app:app --app-dir services/capture --port 8001` with `ZTE_ESCL_URL`. **Demo is web-only** (`/` and `/official`); native Swift/Kotlin wait. Screenshot gallery: [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/) ([docs/demo/](docs/demo/)). Implementation in election order, plus cost lists: [implementation.html](https://twinforces.github.io/zte/implementation.html). Public jobs/paper offer: [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me).

Hygiene: [docs/RECENTGOALS.md](docs/RECENTGOALS.md), [docs/CHANGELOG.md](docs/CHANGELOG.md).
