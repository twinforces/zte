# Observability

**Why:** Every CQRS call should be countable without pulling Grafana into pytest. The port is `ObservabilityDriver`. The default implementation is a stub that discards.

**How:** `NullObservabilityDriver` (default, `from_env` when `ZTE_OTLP_URL` is empty). Tests inject `MemoryObservabilityDriver`. Live OTLP is optional Tempo HTTP. Grafana may be Compose **or** native — [infra/grafana/native](../../infra/grafana/native/). CQRS meters are `command.{Op}` / `query.{Op}` from `observe_http`; handlers do not call `count` themselves. Ids are not series.
