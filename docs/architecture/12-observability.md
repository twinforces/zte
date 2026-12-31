# 12 — Observability

## Why

A toxic office can lie in the product UI. Metrics, traces, and public aggregates are how everyone else notices. Observability is an architectural concern, not an afterthought for Implementers.

## Logging

GELF to Graylog for ops. That is the error catalog. Port is `LogDriver` (`NullLogDriver` default; `GelfLogDriver` when `ZTE_GELF_UDP` is `host:port`). Compose Graylog is profile `logs` (`:12201/udp`). `observe_http` logs 5xx as `{meter} {status}` without the path. 4xx stays a count. Handlers do not import Graylog. Election-meaningful events also as NIST [EEL](https://doi.org/10.6028/NIST.SP.1500-101) JSON.

Off-the-shelf document scanners (Fujitsu, Ricoh, kitchen eSCL) emit images. They do not speak GELF. Do not ask the camera SKU for a vendor error book. Capture CQRS logs 5xx and `ScanDisagreement`; the device stays a camera.

## Metrics

Dropwizard Timer at every CQRS handler and driver call is composition: a Histogram (decaying reservoir, p95/p99) plus a Meter (`mark`, count, 1/5/15 EWMA). Adding rate is another mark, not a fused Timer type. Each request marks the entry, then `{name}.success` or `{name}.error`. Alert on `error_rate` (errors/entries), not the absolute error count. Meter name is `method.op`. Percentiles interpolate `q*(n-1)` so p95 moves on small samples. The Codahale `q*(n+1)` “p95 is max until 20” behavior is a war story, not the number we chart. Voter, fact, and sheet ids stay out of names and tags. **Command** meters may nest `by_actor` for enrolled PIV `actor_key_id` (hostname-shaped; `X-ZTE-Actor-Key-Id`). Chart that series, then tattle. Store pokes never hit the meter: [30-ledger-audit.md](30-ledger-audit.md).

Go and Rust CQRS HTTP share that Timer (`services/observability/timer/`). `GET /metrics` returns `ZTE.TimerSnapshot`. Python keeps `ObservabilityDriver` for the harness. The Timer is an operational necessity, not optional per language.

The port is `ObservabilityDriver`. Default implementation is **`NullObservabilityDriver`**: a stub that does not go anywhere. Pytest never boots Grafana. `MemoryObservabilityDriver` records the same names for tests. Live export is OpenTelemetry Protocol (OTLP, not OLTP) when `ZTE_OTLP_URL` is set.

## Tracing

OpenTelemetry instrumentation. OTLP to Grafana Tempo. Query in Grafana.

Grafana itself may be the **Compose image** or a **native** `grafana server` on the laptop ([infra/grafana/native](../../infra/grafana/native/)), same dashboard JSON, localhost datasources. Docker is not required to look at the bulletin. The ZTE folder has two viewers: bulletin JSON over OpenSearch, and **timers** (`zte-timers.json`) over OTLP `p95` / `m1_rate`. Do not chart a public copy document as latency. Handlers still do not import Grafana. `pytest tests/harness/test_grafana_bulletin.py tests/harness/test_grafana_timers.py`.

## Search / public read models

OpenSearch: public bulletin board, aggregates, image-set index, dashboard backing. Not the permissioned ledger.

## Time

UTC. [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) / [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html) on the wire. Scanner clocks are untrusted; clock skew is a Jepsen and capture concern, not something we "fix" by taking the office NTP as gospel.
