#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
if command -v cargo >/dev/null 2>&1; then
	/bin/sh "$ROOT/../rust/build.sh" >/dev/null
fi
mkdir -p "$ROOT/build"
cd "$ROOT"
go build -o "$ROOT/build/zte-ssl-platform" .
echo "$ROOT/build/zte-ssl-platform"
