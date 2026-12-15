# ZTE (Zero-Trust Election)

Paper is ground truth. The election office is a potentially toxic actor by default. Ordinary ballots stay secret. Scanners produce images only. Counting is separate and triple. Detection is enough: a detected attack triggers a mulligan and a double-cost fine.

This repository is in **Architect** phase. There is no application implementation yet. Read the docs, contracts, and sequence diagrams before writing code.

## How to read this repo

1. [docs/architecture/CHOICES.md](docs/architecture/CHOICES.md) — canonical list of intentional picks (DuckDB, Redis, YAML, languages, …) with why and what we refused.
2. [docs/architecture/00-invariants.md](docs/architecture/00-invariants.md) — locked rules. Do not violate them.
3. [docs/architecture/03-nist-cdf-profile.md](docs/architecture/03-nist-cdf-profile.md) — which NIST Voting CDF types we use, and which fields are forbidden on which ports.
4. [docs/contracts/](docs/contracts/) — driver ports, ZTE JSON Schema extensions, CQRS OpenAPI (REST + JSON only).
5. [docs/sequences/](docs/sequences/) — message flows.
6. [docs/architecture/14-open-questions.md](docs/architecture/14-open-questions.md) — remaining decisions.
7. Notes [15](docs/architecture/15-endorsement.md)–[24](docs/architecture/24-local-store.md).
8. [docs/ORIGIN-PROMPT.md](docs/ORIGIN-PROMPT.md) — historical session prompt and leftover decisions. **Not the spec.**

Vendored, unmodified NIST JSON schemas live in [third_party/nist-cdf/](third_party/nist-cdf/NOTICE.md). XML is never on the ZTE wire. YAML is for human files only, compiled to JSON at ingest.

## Locked executive defaults

- Test harnesses: Python (Playwright bindings allowed).
- Languages (preference): C++ LCD, Go, Rust, Python, JavaScript; Swift on iOS. Triple counters: C++, Go, Rust.
- Web: React + Tailwind. Mobile: Swift iOS, Kotlin Android. No React Native. No Flutter.
- Local non-ledger DB: DuckDB (embedded file). Public bulletin board / search: OpenSearch. Ledger is Fabric, not SQL.
- Async bus: Redis Streams.
- License: MIT.
- Endorsement: 3-of-5; withholding is an attack. Canaries: 1 per party per hour per precinct.
- File identity: SHA-256 of bytes.
- Containers: Docker Compose + plain Dockerfiles. No Kubernetes.
- CI: GitHub Actions. Logging: GELF to Graylog. Metrics: Micrometer/Dropwizard-style. Tracing: OpenTelemetry to Grafana Tempo.
- Time: UTC everywhere, ISO-8601 on the wire.
- Official auth: YubiKey 5 FIPS or equivalent FIDO2/PIV.

## Status

Public repo: https://github.com/twinforces/zte

Hygiene: [docs/RECENTGOALS.md](docs/RECENTGOALS.md), [docs/CHANGELOG.md](docs/CHANGELOG.md).
