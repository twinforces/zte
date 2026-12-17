# Registration service

**Why:** VRI-shaped roll commands, soft-delete only, multi-party endorsement via LedgerDriver.

DuckDB working set; Fabric ink on uvicorn. Load-bearing roll CQRS HTTP is Go / Rust (`http-go/`, `http-rust/`). Python stays the harness. See [docs/services/registration.md](../../docs/services/registration.md).

```
./infra/fabric/native/up.sh
pip install -r requirements.txt
pytest
ZTE_LEDGER=fabric uvicorn app:app --app-dir services/registration
```
