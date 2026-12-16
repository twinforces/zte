# GitHub Actions

CI parses vendored JSON, runs `pytest` (registration HTTP, attack fixtures, ACK ViewModel, Fabric driver mock, OpenAPI contract), `npm test` for the web ViewModel, and generates API docs from `zte-cqrs.yaml` (`scripts/generate_api_docs.py`) as an artifact.

Workflow: [.github/workflows/contracts.yml](../../.github/workflows/contracts.yml)
