#!/bin/sh
# Build the Rust occupancy counter. cargo + png crate.
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
cd "$ROOT"
cargo build --release --offline 2>/dev/null || cargo build --release
echo "$ROOT/target/release/zte-counter-rust"
