# Native Grafana

Same idea as the native Fabric lab: **no Docker required** to look at the bulletin dashboard.

Compose Grafana is still valid (`docker compose up grafana`). This tree is the brew/laptop twin. Provisioning points at **localhost** OpenSearch (`:9200`) and Tempo (`:3200`), not the Compose DNS names `opensearch` / `tempo`.

```
# OpenSearch and Tempo still have to listen (Compose, or your own binaries).
./up.sh
# Grafana http://127.0.0.1:3000  (anonymous Viewer if GF_AUTH_ANONYMOUS_ENABLED=true)
./down.sh
```

`up.sh` looks for `grafana` or `grafana-server` on `PATH` (Homebrew `grafana` formula). It does not download a binary. Dashboard JSON is reused from [compose provisioning](../../compose/grafana/provisioning/dashboards/json/). Bulletin JSON is OpenSearch. Timer p95 / `m1_rate` is the `zte-timers` dashboard (`zte-otlp`), not the bulletin index.

Handlers never talk to Grafana. They talk `ObservabilityDriver` / `BulletinBoardDriver`.
