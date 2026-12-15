# Contracts

## Why

Implementers should not invent request bodies. Public JSON Schema plus OpenAPI is the CQRS surface. NIST types are vendored; ZTE types live in `zte-extensions.json`.

## Files

- [openapi/zte-cqrs.yaml](openapi/zte-cqrs.yaml) — REST + JSON commands and queries.
- [zte-extensions.json](zte-extensions.json) — ZTE-only types.
- [drivers/](drivers/) — port Why-notes. Payload types `$ref` this folder and `third_party/nist-cdf/`.

## Rules

- No XML on the wire.
- ImagingDriver never accepts or returns NIST CVR.
- LedgerDriver has no hard-delete operation.
- Times are UTC ISO-8601.
