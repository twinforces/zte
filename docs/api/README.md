# API docs (generated)

**Source of truth:** [../contracts/openapi/zte-cqrs.yaml](../contracts/openapi/zte-cqrs.yaml)

Do not hand-edit `index.html`. Regenerate:

```
python3 scripts/generate_api_docs.py
```

CI runs the same command on every push (`--check` after generate so a stale HTML fails the build). The live registration service serves the **same YAML** at `/docs` and `/redoc` (FastAPI is not allowed a private schema).

Hard-delete is not in the spec. Soft-delete only.
