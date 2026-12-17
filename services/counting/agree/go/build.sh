#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/build"
cd "$ROOT"
go build -o "$ROOT/build/zte-agree-go" .
echo "$ROOT/build/zte-agree-go"
