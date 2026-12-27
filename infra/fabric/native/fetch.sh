#!/usr/bin/env bash
# Download pinned Fabric native binaries (see ../VERSION). No Docker images.
# Darwin and Linux. Windows is not this lab.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
VER="$(tr -d '[:space:]' < "$ROOT/../VERSION")"
OS="$(uname -s)"
ARCH="$(uname -m)"
case "$OS-$ARCH" in
	Darwin-arm64|Darwin-aarch64) PLAT=darwin-arm64 ;;
	Darwin-x86_64) PLAT=darwin-amd64 ;;
	Linux-x86_64) PLAT=linux-amd64 ;;
	Linux-aarch64|Linux-arm64) PLAT=linux-arm64 ;;
	*)
		echo "unsupported $OS $ARCH"
		exit 1
		;;
esac
TAR="hyperledger-fabric-${PLAT}-${VER}.tar.gz"
URL="https://github.com/hyperledger/fabric/releases/download/v${VER}/${TAR}"
# v2.5.17 GitHub release tarballs, sha256 of the gzip.
WANT_darwin_arm64="a18b15544cfc96fe00575fbc1528b1a272f846b756e4101b5744d601ffe71665"
WANT_darwin_amd64="2c163cb1578c9e932469f98c0bad9fa8b4ddd7a7ab367896f6668e5883dde97b"
WANT_linux_amd64="a02488a6c08992f841f0b100c3654fb71f234a9daff67a3bb476fa3b6d59221c"
WANT_linux_arm64="56d56e1942346b49dd8f84e70bf62dbeb43403e5a5d90e9026069686d366ca4d"
eval "WANT=\$WANT_${PLAT//-/_}"

digest() {
	if command -v sha256sum >/dev/null 2>&1; then
		sha256sum "$1" | awk '{print $1}'
	elif command -v shasum >/dev/null 2>&1; then
		shasum -a 256 "$1" | awk '{print $1}'
	else
		openssl dgst -sha256 "$1" | awk '{print $NF}'
	fi
}

cd "$ROOT"
if [[ ! -f "$TAR" ]]; then
	curl -fsSL -o "$TAR" "$URL"
fi
GOT="$(digest "$TAR")"
if [[ "$GOT" != "$WANT" ]]; then
	echo "sha256 mismatch for $TAR: $GOT want $WANT"
	exit 1
fi
tar -xzf "$TAR"
./bin/peer version | head -5
echo "ok $VER $PLAT"
