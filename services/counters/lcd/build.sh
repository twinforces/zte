#!/bin/sh
# Shared C++ LCD: file SHA-256 and packed grayscale copy. No cmake. No mark classification.
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/build"
clang++ -std=c++17 -O2 -Wall \
  -o "$ROOT/build/zte-lcd" \
  "$ROOT/lcd.cpp"
echo "$ROOT/build/zte-lcd"
