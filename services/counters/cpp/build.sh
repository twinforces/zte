#!/bin/sh
# Build the first C++ occupancy counter. clang++ or g++ + zlib.
# cmake is optional.
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
ZTE="$ROOT"
while [ ! -f "$ZTE/scripts/cxx.sh" ]; do
	ZTE="$(CDPATH= cd -- "$ZTE/.." && pwd)"
	[ "$ZTE" != / ] || { echo "scripts/cxx.sh not found"; exit 1; }
done
# shellcheck disable=SC1091
. "$ZTE/scripts/cxx.sh"
mkdir -p "$ROOT/build"
if command -v cmake >/dev/null 2>&1; then
	cmake -S "$ROOT" -B "$ROOT/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER="$CXX"
	cmake --build "$ROOT/build"
else
	"$CXX" -std=c++17 -O2 -Wall \
		-o "$ROOT/build/zte-counter-cpp" \
		"$ROOT/png_luma.cpp" "$ROOT/counter.cpp" \
		-lz
fi
echo "$ROOT/build/zte-counter-cpp"
