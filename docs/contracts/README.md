# Contracts

## Why

Implementers should not invent request bodies. Public JSON Schema plus OpenAPI is the CQRS surface. NIST types are vendored; ZTE types live in `zte-extensions.json`. Publications: [REFERENCES.md](../sources/REFERENCES.md).

Human API docs are generated from [openapi/zte-cqrs.yaml](openapi/zte-cqrs.yaml) on every CI run (`python3 scripts/generate_api_docs.py` → `docs/api/index.html`). FastAPI `/docs` loads that YAML; it must not autogen a private schema.

## Files

- [openapi/zte-cqrs.yaml](openapi/zte-cqrs.yaml) — REST + JSON commands and queries.
- [zte-extensions.json](zte-extensions.json) — ZTE-only types.
- [drivers/](drivers/) — port Why-notes. Payload types `$ref` this folder and `third_party/nist-cdf/`.

## Rules

- No XML on the CQRS wire. Device eSCL/IPP tickets may be XML.
- ImagingDriver never accepts or returns NIST [CVR](https://doi.org/10.6028/NIST.SP.1500-103).
- LedgerDriver has no hard-delete operation.
- Times are UTC [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html).
