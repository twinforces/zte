# Public bulletin board

**Why:** OpenSearch-backed public read model. Not the permissioned ledger. Last-name and first-name frequencies plus aggregates are counts only.

**Live:** `OpenSearchBulletinBoard` (`ZTE_OPENSEARCH_URL`, default `http://127.0.0.1:9200` when Compose is up). Tests inject `MemoryBulletinBoard`. Registration publishes after an accepted 3-of-5 roll change. Capture `PublishImages` publishes `ZTE.PublishedImageSet`. Counting publishes `ZTE.CounterAgreement` / `ZTE.OccupancyWires` (or `ZTE.CounterDisagreement`). Audit publishes `ZTE.RLADiscrepancy` and `ZTE.RLAPaperDisagreement`. Handlers do not import the OpenSearch client; they talk to this port.

```
docker compose up -d opensearch grafana redis tempo
# Grafana :3000 (anonymous viewer). Dashboard folder ZTE.
# OpenSearch :9200 index zte-bulletin.
```

Graylog is `docker compose --profile logs up` (Mongo + GELF). It is not the bulletin board.
