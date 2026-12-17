#!/bin/sh
# What a new machine must already have. Does not install packages.
# Darwin and Linux. Windows is not this lab.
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

echo "ZTE doctor  root=$ROOT  os=$(uname -s) arch=$(uname -m)"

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
if command -v go >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1; then
	python3 - <<'PY' || ok=0
import subprocess, sys
try:
    out = subprocess.check_output(["go", "env", "GOVERSION"], text=True).strip()
except Exception:
    out = subprocess.check_output(["go", "version"], text=True).split()[2]
s = out[2:] if out.startswith("go") else out
parts = s.split(".")
try:
    maj, mn = int(parts[0]), int(parts[1]) if len(parts) > 1 else 0
except ValueError:
    print("fail  could not parse go version", out)
    raise SystemExit(1)
if (maj, mn) < (1, 23):
    print("fail  go >= 1.23 required, got", out)
    raise SystemExit(1)
print("ok    go", out, "(>= 1.23)")
PY
fi

need_cmd rustc || true
need_cmd cargo || true
CXX_BIN=
if command -v clang++ >/dev/null 2>&1; then
	CXX_BIN=clang++
	have "clang++ $(clang++ --version | head -n 1)"
elif command -v g++ >/dev/null 2>&1; then
	CXX_BIN=g++
	have "g++ $(g++ --version | head -n 1)"
else
	fail "clang++ or g++ not on PATH (C++ occupancy / Boring Image Rectangles)"
fi
if command -v openssl >/dev/null 2>&1; then
	have "openssl $(openssl version)"
else
	fail "openssl not on PATH (Python ssl / libssl probe)"
fi
if [ -n "$CXX_BIN" ]; then
	if printf '#include <zlib.h>\nint main(){return 0;}\n' | "$CXX_BIN" -x c++ -E - >/dev/null 2>&1; then
		have "zlib.h (via $CXX_BIN)"
	else
		warn "zlib.h not visible to $CXX_BIN (C++ occupancy needs zlib; Linux: zlib1g-dev)"
	fi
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
echo "Required: python3>=3.11 go>=1.23 rustc cargo clang++-or-g++ openssl"
echo "Optional: node npm docker  Fabric lab is ./infra/fabric/native/fetch.sh (not doctor)"
echo "macOS:  xcode-select --install ; brew install go rust python@3 openssl"
echo "Linux:  sudo apt install python3 python3-venv python3-pip g++ zlib1g-dev libssl-dev openssl curl"
echo "        Go 1.23+ and Rust from their sites if distro packages are old. Not Windows."
echo "Then: ./scripts/bootstrap.sh"

if [ "$ok" -eq 1 ]; then
	echo "doctor ok"
	exit 0
fi
echo "doctor fail"
exit 1
