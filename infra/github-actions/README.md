# GitHub Actions

CI parses vendored JSON, runs `pytest` **with Go 1.26.12, Rust 1.84, and g++** so occupancy / CQRS HTTP / `zte-ssl-platform` **build** instead of skip (`ZTE_CI_REQUIRE_NATIVE=1`). Live Fabric (`:7474`) still skips. `npm test` for the web ViewModel. API docs from `zte-cqrs.yaml` (`scripts/generate_api_docs.py`) as an artifact.

`consume.yml` inventories lockfiles (`govulncheck`, `pip-audit`, `npm audit`, crates.io OSV), joins ids to `twinforces/cve-terminator` `prompts/index.json`, and fails on hits not listed in `docs/security/consume-allow.txt`. It does not ingest NVD and does not patch.

Workflows: [.github/workflows/contracts.yml](../../.github/workflows/contracts.yml), [.github/workflows/consume.yml](../../.github/workflows/consume.yml)
