#!/bin/sh
# Build the first C++ occupancy counter. Apple clang + zlib.
# cmake is optional; clang++ is enough on a Mac with Command Line Tools.
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/build"
if command -v cmake >/dev/null 2>&1; then
  cmake -S "$ROOT" -B "$ROOT/build" -DCMAKE_BUILD_TYPE=Release
  cmake --build "$ROOT/build"
else
  clang++ -std=c++17 -O2 -Wall \
    -o "$ROOT/build/zte-counter-cpp" \
    "$ROOT/png_luma.cpp" "$ROOT/counter.cpp" \
    -lz
fi
echo "$ROOT/build/zte-counter-cpp"
