# ObservabilityDriver

## Why

A toxic office can lie in the product UI. Metrics and traces are how everyone else notices. Grafana and Tempo will change. The rest of the system must not import an OpenTelemetry SDK.

## Contract

- `count(name, n=1, **tags)` — Micrometer/Dropwizard-style counter at CQRS and driver boundaries.
- `span(name, **tags)` — context manager. One OpenTelemetry Protocol (OTLP) span name, not a nested SDK.

**Default:** `NullObservabilityDriver` — the stub that goes nowhere. Pytest never needs Grafana.

**Harness:** `MemoryObservabilityDriver` records the same names in lists.

**Live later:** `OtlpObservabilityDriver` when `ZTE_OTLP_URL` is set (Tempo OTLP HTTP, often `:4318`). Export failure must not unwind a command.

**Grafana:** Compose image **or native** `grafana server` with [infra/grafana/native](../../infra/grafana/native/). Same dashboard JSON. Datasources on localhost vs Compose DNS.

**Forbidden:** importing Grafana/Tempo clients from a View or a CQRS handler; treating dashboards as the ledger; requiring Docker to run tests.
