#!/bin/sh
# Boring Image Rectangles: file SHA-256 and packed grayscale copy. No cmake. No mark classification.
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
CRYPTO=""
if [ "$(uname -s)" != Darwin ]; then
	CRYPTO="-lcrypto"
fi
"$CXX" -std=c++17 -O2 -Wall \
	-o "$ROOT/build/zte-boring-rects" \
	"$ROOT/rects.cpp" $CRYPTO
echo "$ROOT/build/zte-boring-rects"
