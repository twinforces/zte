# GitHub Actions

CI parses vendored JSON, runs `pytest` **with Go 1.26.12, Rust 1.84, and g++** so occupancy / CQRS HTTP / `zte-ssl-platform` **build** instead of skip (`ZTE_CI_REQUIRE_NATIVE=1`). Live Fabric (`:7474`) still skips. Harness apt also installs `libssl-dev`, DejaVu, and Noto Color Emoji. `npm test` for the web ViewModel checkouts `twinforces/grumpy-react`, symlinks it to `../grumpy-react` so `file:../../../grumpy-react` resolves, and installs the `react` peer next to that checkout (`QueryFetcher.js` does not see `clients/web/node_modules`). API docs from `zte-cqrs.yaml` (`scripts/generate_api_docs.py`) as an artifact.

`consume.yml` inventories ZTE lockfiles (`govulncheck`, `pip-audit`, `npm audit`, crates.io OSV), joins ids to `twinforces/cve-terminator` `prompts/index.json`, and fails on hits not listed in `docs/security/consume-allow.txt`. Job `consume-fabric` fetches the pinned 2.5.17 tarball, clones `hyperledger/fabric` at that tag, binary-scans `peer`/`orderer`, source-scans the tree, and joins against `docs/security/consume-allow-fabric.txt`. It does not ingest NVD, does not patch Fabric, and does not rewrite the pin.

Workflows: [.github/workflows/contracts.yml](../../.github/workflows/contracts.yml), [.github/workflows/consume.yml](../../.github/workflows/consume.yml)
