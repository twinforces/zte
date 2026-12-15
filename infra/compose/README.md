# Compose

Named dependencies only. No application images in this pass.

Root [docker-compose.yml](../../docker-compose.yml) lists Postgres, Redis (Streams), OpenSearch, Graylog, Grafana, Tempo.

Why Compose not Kubernetes: the locked default is a jurisdiction-sized stack that a county IT shop can run from files in git.
