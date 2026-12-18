# Compose

Named dependencies only. No application images in this pass.

Root [docker-compose.yml](../../docker-compose.yml) boots Redis (Streams), OpenSearch (public bulletin), Grafana (provisioned dashboard + OpenSearch/Tempo datasources), and Tempo. Graylog is profile `logs` (needs Mongo). Local working data is DuckDB files, not a Postgres container. Fabric **2.5.16** is pinned in [infra/fabric/VERSION](../fabric/VERSION). The ledger lab is **native binaries**, not a Compose service: [infra/fabric/native](../fabric/native/).

```
docker compose up -d
# OpenSearch http://127.0.0.1:9200
# Grafana http://127.0.0.1:3000  (anonymous Viewer; admin/admin)
# Redis 6379  Tempo 3200 / OTLP 4317+4318
```

Registration publishes frequency reports when `ZTE_OPENSEARCH_URL` is set. Tests stay on `MemoryBulletinBoard`.

Compose is optional. Docker on a laptop is memory thrash; Grafana and Fabric have native twins. Kubernetes is not banned on technical merit (it is slow to operate). It is not the precinct laptop, not v1, and not a clerk control plane. A funded observer/bulletin cloud may use it later. A county IT shop can still run this file from git if they have RAM.

Grafana **without Docker:** [native Grafana](../grafana/native/) (`./up.sh` if `grafana-server` is on `PATH`). Datasources are localhost, not Compose DNS. CQRS still talks `ObservabilityDriver`, default Null.
