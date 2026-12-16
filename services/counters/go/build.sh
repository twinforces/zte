#!/bin/sh
# Build the Go occupancy counter. Stdlib image/png only.
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/build"
cd "$ROOT"
go build -o "$ROOT/build/zte-counter-go" .
echo "$ROOT/build/zte-counter-go"
