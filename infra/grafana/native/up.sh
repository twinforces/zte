#!/usr/bin/env bash
# Native Grafana on localhost. No Docker. Same dashboards as Compose.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
HERE="$(cd "$(dirname "$0")" && pwd)"
RUN="$HERE/run"
JSON="$ROOT/infra/compose/grafana/provisioning/dashboards/json"
mkdir -p "$RUN/provisioning/datasources" "$RUN/provisioning/dashboards"
cp "$HERE/provisioning/datasources/datasources.yml" "$RUN/provisioning/datasources/"
cat > "$RUN/provisioning/dashboards/dashboards.yml" <<EOF
apiVersion: 1

providers:
  - name: zte
    orgId: 1
    folder: ZTE
    type: file
    disableDeletion: false
    updateIntervalSeconds: 30
    options:
      path: $JSON
EOF

BIN="$(command -v grafana-server || true)"
if [[ -z "$BIN" ]]; then
  BIN="$(command -v grafana || true)"
fi
if [[ -z "$BIN" ]]; then
  echo "grafana-server not on PATH. brew install grafana (or use docker compose up grafana)" >&2
  exit 1
fi

export GF_PATHS_PROVISIONING="$RUN/provisioning"
export GF_SECURITY_ADMIN_USER="${GF_SECURITY_ADMIN_USER:-admin}"
export GF_SECURITY_ADMIN_PASSWORD="${GF_SECURITY_ADMIN_PASSWORD:-admin}"
export GF_USERS_ALLOW_SIGN_UP=false
export GF_AUTH_ANONYMOUS_ENABLED="${GF_AUTH_ANONYMOUS_ENABLED:-true}"
export GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer
export GF_SERVER_HTTP_PORT="${GF_SERVER_HTTP_PORT:-3000}"

if [[ "$(basename "$BIN")" == "grafana" ]]; then
  "$BIN" server >"$RUN/grafana.log" 2>&1 &
else
  "$BIN" >"$RUN/grafana.log" 2>&1 &
fi
echo $! > "$RUN/grafana.pid"
echo "Grafana http://127.0.0.1:${GF_SERVER_HTTP_PORT}  pid $(cat "$RUN/grafana.pid")"
echo "Provisioning $GF_PATHS_PROVISIONING (OpenSearch/Tempo on localhost)"
