# ZTE (Zero-Trust Election)

Paper is ground truth. The election office is a potentially toxic actor by default. Ordinary ballots stay secret. Scanners produce images only. Counting is separate and triple. Detection is enough: a detected attack triggers a mulligan and a double-cost fine.

This repository is in **Architect** phase. There is no application implementation yet. Read the docs, contracts, and sequence diagrams before writing code.

## How to read this repo

1. [docs/architecture/00-invariants.md](docs/architecture/00-invariants.md) — locked rules. Do not violate them.
2. [docs/architecture/03-nist-cdf-profile.md](docs/architecture/03-nist-cdf-profile.md) — which NIST Voting CDF types we use, and which fields are forbidden on which ports.
3. [docs/contracts/](docs/contracts/) — driver ports, ZTE JSON Schema extensions, CQRS OpenAPI (REST + JSON only).
4. [docs/sequences/](docs/sequences/) — message flows.
5. [docs/architecture/14-open-questions.md](docs/architecture/14-open-questions.md) — decisions still owed before Implementer slices.

Vendored, unmodified NIST JSON schemas live in [third_party/nist-cdf/](third_party/nist-cdf/NOTICE.md). XML is never on the ZTE wire.

## Locked executive defaults

- Test harnesses: Python (Playwright bindings allowed).
- Web: React + Tailwind. Mobile: React Native or Flutter (shared codebase; not chosen yet).
- Local non-ledger DB: Postgres. Public bulletin board / search: OpenSearch.
- Async bus (if needed): NATS or Redis Streams (not chosen yet).
- Containers: Docker Compose + plain Dockerfiles. No Kubernetes.
- CI: GitHub Actions. Logging: GELF to Graylog. Metrics: Micrometer/Dropwizard-style. Tracing: OpenTelemetry to Grafana Tempo.
- Time: UTC everywhere, ISO-8601 on the wire.
- Official auth: YubiKey 5 FIPS or equivalent FIDO2/PIV.

## Status

Public repo: https://github.com/twinforces/zte

Hygiene: [docs/RECENTGOALS.md](docs/RECENTGOALS.md), [docs/CHANGELOG.md](docs/CHANGELOG.md).
