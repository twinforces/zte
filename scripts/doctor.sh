#!/bin/sh
# What a new machine must already have. Does not install packages.
set -u
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 2

ok=1
warn() { printf 'warn  %s\n' "$1"; }
fail() { printf 'fail  %s\n' "$1"; ok=0; }
have() { printf 'ok    %s\n' "$1"; }

need_cmd() {
	name=$1
	if command -v "$name" >/dev/null 2>&1; then
		ver=$("$name" --version 2>/dev/null | head -n 1 | tr -d '\r')
		if [ -z "$ver" ]; then
			ver=$("$name" version 2>/dev/null | head -n 1 | tr -d '\r')
		fi
		have "$name $ver"
		return 0
	fi
	fail "$name not on PATH"
	return 1
}

echo "ZTE doctor  root=$ROOT"

need_cmd python3 || true
if command -v python3 >/dev/null 2>&1; then
	python3 - <<'PY' || ok=0
import sys
if sys.version_info < (3, 11):
    print("fail  python3 >= 3.11 required, got", sys.version.split()[0])
    raise SystemExit(1)
print("ok    python", sys.version.split()[0])
PY
fi

need_cmd go || true
need_cmd rustc || true
need_cmd cargo || true
if command -v clang++ >/dev/null 2>&1; then
	have "clang++ $(clang++ --version | head -n 1)"
else
	fail "clang++ not on PATH (C++ occupancy / Boring Image Rectangles / Mac Command Line Tools)"
fi
if command -v openssl >/dev/null 2>&1; then
	have "openssl $(openssl version)"
else
	fail "openssl not on PATH (Python ssl / libssl probe)"
fi
if command -v node >/dev/null 2>&1; then
	have "node $(node --version)"
else
	warn "node missing (clients/web npm test skipped)"
fi
if command -v npm >/dev/null 2>&1; then
	have "npm $(npm --version)"
else
	warn "npm missing"
fi
if command -v docker >/dev/null 2>&1; then
	have "docker $(docker --version 2>/dev/null | head -n 1)"
else
	warn "docker missing (OpenSearch / Compose Grafana optional)"
fi

echo
echo "Required: python3>=3.11 go rustc cargo clang++ openssl"
echo "Optional: node npm docker  Fabric lab is ./infra/fabric/native/fetch.sh (not doctor)"
echo "macOS: xcode-select --install ; brew install go rust python@3 openssl"
echo "Then: ./scripts/bootstrap.sh"

if [ "$ok" -eq 1 ]; then
	echo "doctor ok"
	exit 0
fi
echo "doctor fail"
exit 1
