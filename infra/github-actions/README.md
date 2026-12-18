# GitHub Actions

CI parses vendored JSON, runs `pytest` **with Go 1.23, Rust 1.84, and g++** so occupancy / CQRS HTTP / `zte-ssl-platform` **build** instead of skip (`ZTE_CI_REQUIRE_NATIVE=1`). Live Fabric (`:7474`) still skips. `npm test` for the web ViewModel. API docs from `zte-cqrs.yaml` (`scripts/generate_api_docs.py`) as an artifact.

Workflow: [.github/workflows/contracts.yml](../../.github/workflows/contracts.yml)
