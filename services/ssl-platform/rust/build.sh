#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
cd "$ROOT"
cargo build --release
echo "$ROOT/target/release/zte-ssl-platform-rust"
