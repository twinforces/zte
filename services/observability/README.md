# Observability

**Why:** Every CQRS call should be countable without pulling Grafana into pytest. The port is `ObservabilityDriver`. The default implementation is a stub that discards.

**How:** `time(name)` is a Dropwizard Timer (`dw_timer.py`). Errors are `{name}.error` counts. Null default. Memory for pytest. OTLP optional. Ids are not series. p95 is max until 20 samples.
