# Registration service

**Why:** VRI-shaped roll commands, soft-delete only, multi-party endorsement via LedgerDriver.

Slice 1: FastAPI + DuckDB fake. See [docs/services/registration.md](../../docs/services/registration.md).

```
pip install -r requirements.txt
pytest
uvicorn app:app --app-dir services/registration
```
