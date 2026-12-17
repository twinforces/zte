# Observability

**Why:** Every CQRS call should be countable without pulling Grafana into pytest. The port is `ObservabilityDriver`. The default implementation is a stub that discards.

**How:** `time(name)` is a Dropwizard Timer (`dw_timer.py`): Histogram plus Meter. Go and Rust copies live under `timer/` and wrap CQRS HTTP. Errors are `{name}.error` counts. Null default. Memory for pytest. OTLP optional. Ids are not series. p95 interpolates; 1/5/15 EWMA rates stay. Ops logs are a separate `LogDriver` (`gelf.py`): Null default, GELF UDP when `ZTE_GELF_UDP` is set. HTTP 5xx also GELF as `{meter} {status}`. Graylog is a viewer.
