#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/build"
clang++ -std=c++17 -O2 -Wall -o "$ROOT/build/zte-shuffle-cpp" "$ROOT/shuffle.cpp"
echo "$ROOT/build/zte-shuffle-cpp"
