# ObservabilityDriver

## Why

A toxic office can lie in the product UI. Metrics and traces are how everyone else notices. Grafana and Tempo will change. The rest of the system must not import an OpenTelemetry SDK.

## Contract

- `count(name, n=1, **tags)` — Micrometer/Dropwizard-style counter. CQRS meter identity is `command.{Op}` / `query.{Op}` (or `{httpMethod}.{route}` for health/objects). Status may be a tag. Path, query string, and ids never enter the name or tags.
- `span(name, **tags)` — same name as the meter. One OpenTelemetry Protocol (OTLP) span, not a nested SDK.
- HTTP services call `observe_http` once in middleware. Handlers do not count per method.

**Default:** `NullObservabilityDriver` — the stub that goes nowhere. Pytest never needs Grafana.

**Harness:** `MemoryObservabilityDriver` records the same names in lists.

**Live later:** `OtlpObservabilityDriver` when `ZTE_OTLP_URL` is set (Tempo OTLP HTTP, often `:4318`). `count` POSTs `{name, n, tags}` to `/v1/metrics`. Export failure must not unwind a command. No OpenTelemetry SDK.

**Grafana:** Compose image **or native** `grafana server` with [infra/grafana/native](../../infra/grafana/native/). Same dashboard JSON. Datasources on localhost vs Compose DNS.

**Forbidden:** importing Grafana/Tempo clients from a View or a CQRS handler; treating dashboards as the ledger; requiring Docker to run tests.
