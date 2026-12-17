# ObservabilityDriver

## Why

A toxic office can lie in the product UI. Metrics and traces are how everyone else notices. Grafana and Tempo will change. The rest of the system must not import an OpenTelemetry SDK.

## Contract

- `time(name)` — Dropwizard Timer: Histogram (exponentially decaying reservoir, size 1028, alpha 0.015) composed with a Meter (`mark`, count, mean rate, 1/5/15 EWMA on a 5s tick). Percentiles interpolate `q * (n - 1)` so p95 is not stuck at max on a quiet office. CQRS identity is `command.{Op}` / `query.{Op}`. Voter and fact ids never enter the name or tags. Command snapshots may nest `by_actor` for enrolled PIV (`X-ZTE-Actor-Key-Id`).
- `count(name, n=1, **tags)` — after the entry Timer, mark `{name}.success` or `{name}.error` (low-cardinality `status` tag). `error_rate` is errors/entries. Alert on the ratio. Not a substitute for `time`.
- `span(name, **tags)` — same name as the timer. One OpenTelemetry Protocol (OTLP) span, not a nested SDK.
- HTTP services call `observe_http` once in middleware (`time` the entry, then success or error). Handlers do not time per method. Native Go/Rust HTTP wrap the same way and serve `GET /metrics` as `ZTE.TimerSnapshot` with `error_rate`.

**Default:** `NullObservabilityDriver` — the stub that goes nowhere. Pytest never needs Grafana.

**Harness:** `MemoryObservabilityDriver` records the same names in lists.

**Live later:** `OtlpObservabilityDriver` when `ZTE_OTLP_URL` is set (Tempo OTLP HTTP, often `:4318`). `count` POSTs `{name, n, tags}` to `/v1/metrics`. Export failure must not unwind a command. No OpenTelemetry SDK.

**Grafana:** Compose image **or native** `grafana server` with [infra/grafana/native](../../infra/grafana/native/). Same dashboard JSON. Datasources on localhost vs Compose DNS.

**Logs:** ops lines are `LogDriver` ([LogDriver.md](LogDriver.md)), not this Timer port.

**Forbidden:** importing Grafana/Tempo clients from a View or a CQRS handler; treating dashboards as the ledger; requiring Docker to run tests.
