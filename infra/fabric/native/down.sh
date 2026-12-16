#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
RUN="$ROOT/run"
if [[ -d "$RUN" ]]; then
  for p in "$RUN"/*.pid; do
    [[ -f "$p" ]] || continue
    kill "$(cat "$p")" 2>/dev/null || true
    rm -f "$p"
  done
fi
# leftover listeners from a crashed lab
for port in 7050 7051 7052 9443 9999 7474; do
  pid="$(lsof -tiTCP:$port -sTCP:LISTEN 2>/dev/null || true)"
  if [[ -n "${pid:-}" ]]; then
    kill $pid 2>/dev/null || true
  fi
done
echo "native fabric lab stopped"
