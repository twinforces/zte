#!/usr/bin/env bash
# Download pinned Fabric 2.5.16 native binaries. No Docker images.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
VER="$(tr -d '[:space:]' < "$ROOT/../VERSION")"
ARCH="$(uname -m)"
case "$ARCH" in
  arm64|aarch64) PLAT=darwin-arm64 ;;
  x86_64) PLAT=darwin-amd64 ;;
  *) echo "unsupported arch $ARCH"; exit 1 ;;
esac
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "this lab script is Darwin; use the linux-$ARCH tarball on Linux"
  exit 1
fi
TAR="hyperledger-fabric-${PLAT}-${VER}.tar.gz"
URL="https://github.com/hyperledger/fabric/releases/download/v${VER}/${TAR}"
# darwin-arm64 2.5.16
WANT_ARM="9f226e9c7e40f81b4f76db349438f8742beeb43d88519b73f2095e4f65f3ab42"
cd "$ROOT"
if [[ ! -f "$TAR" ]]; then
  curl -fsSL -o "$TAR" "$URL"
fi
GOT="$(shasum -a 256 "$TAR" | awk '{print $1}')"
if [[ "$PLAT" == "darwin-arm64" && "$GOT" != "$WANT_ARM" ]]; then
  echo "sha256 mismatch: $GOT"
  exit 1
fi
tar -xzf "$TAR"
./bin/peer version | head -5
echo "ok $VER $PLAT"
