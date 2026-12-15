# 12 — Observability

## Why

A toxic office can lie in the product UI. Metrics, traces, and public aggregates are how everyone else notices. Observability is an architectural concern, not an afterthought for Implementers.

## Logging

GELF to Graylog for ops. Election-meaningful events also as NIST EEL JSON.

## Metrics

Micrometer or Dropwizard/Yammer-style meters at every CQRS handler and every driver call: count, error, latency. Grafana dashboards.

## Tracing

OpenTelemetry instrumentation. OTLP to Grafana Tempo. Query in Grafana.

## Search / public read models

OpenSearch: public bulletin board, aggregates, image-set index, dashboard backing. Not the permissioned ledger.

## Time

UTC. ISO-8601 on the wire. Scanner clocks are untrusted; clock skew is a Jepsen and capture concern, not something we "fix" by taking the office NTP as gospel.
