# Services

CQRS services talking only to driver ports. Registration, capture, counting, and audit are live HTTP. Election-day load is a Go cannon (`load/go/`), not Python. Ledger store vs journal is a Go auditor (`ledger-audit/go/`). Red-team twins will live beside the live service (`*-redteam`) later, same OpenAPI. C++ / Go / Rust occupancy counters are CLIs under `counters/`, not HTTP handlers. Occupancy agreement is `counting/agree.py` (no mark interpretation). Audit `SubmitObserverReport` is evidence, not a veto.

See [docs/architecture/01-system-context.md](../docs/architecture/01-system-context.md).
