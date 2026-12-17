#!/usr/bin/env bash
# Download pinned Fabric 2.5.16 native binaries. No Docker images.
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
# v2.5.16 GitHub release tarballs, sha256 of the gzip.
WANT_darwin_arm64="9f226e9c7e40f81b4f76db349438f8742beeb43d88519b73f2095e4f65f3ab42"
WANT_darwin_amd64="18acff3d9b782ddfc11b285af85f6e9f4a8d47504d8e6d230d1993f8e08833a6"
WANT_linux_amd64="18c91e7f2f11b601e6622cc70454d568af897707ee9adf111e9fa91a233881bf"
WANT_linux_arm64="c3c1809afab1998e9f2dd37ccd7fc5fa97658cdeaaa9ca0de29e896bf6dee029"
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
