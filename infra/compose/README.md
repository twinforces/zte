# Compose

Named dependencies only. No application images in this pass.

Root [docker-compose.yml](../../docker-compose.yml) lists Redis (Streams), OpenSearch, Graylog, Grafana, Tempo. Local working data is DuckDB files, not a Postgres container. Fabric **2.5.16** is pinned in [infra/fabric/VERSION](../fabric/VERSION). The ledger lab is **native binaries**, not a Compose service: [infra/fabric/native](../fabric/native/).

Why Compose not Kubernetes: the locked default is a jurisdiction-sized stack that a county IT shop can run from files in git.
