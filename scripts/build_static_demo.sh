#!/usr/bin/env bash
# Bundle the web client as a clickable GitHub Pages walkthrough under /zte/app/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WEB="$ROOT/clients/web"
OUT="$ROOT/docs/demo/app"
SHEET="$ROOT/docs/demo/shots/ballot-sheet-web.png"

cd "$WEB"
ZTE_PAGES_BASE=/zte/app/ VITE_STATIC_DEMO=1 npx vite build --outDir "$OUT" --emptyOutDir

mkdir -p "$OUT/objects"
if [[ -f "$SHEET" ]]; then
  cp "$SHEET" "$OUT/objects/sheet.png"
fi

# GitHub Pages directory indexes for clerk desks (no SPA rewrite).
while IFS= read -r desk; do
  mkdir -p "$OUT/$desk"
  cp "$OUT/index.html" "$OUT/$desk/index.html"
done <<'EOF'
official
official/register
official/create
official/ballotdesign
official/clerks
official/cure
official/inventory
official/marks
official/proofing
official/schema
official/config
official/hardware
EOF

cp "$OUT/index.html" "$OUT/404.html"
echo "static demo → $OUT"
