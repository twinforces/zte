#!/bin/sh
# Clone → venv → native bins → ssl-platform → pytest.
# Does not brew-install. Does not fetch Fabric unless --with-fabric.
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

WITH_FABRIC=0
NO_TEST=0
for a in "$@"; do
	case "$a" in
	--with-fabric) WITH_FABRIC=1 ;;
	--no-test) NO_TEST=1 ;;
	--help|-h)
		echo "usage: ./scripts/bootstrap.sh [--with-fabric] [--no-test]"
		exit 0
		;;
	*)
		echo "unknown arg: $a" >&2
		exit 2
		;;
	esac
done

/bin/sh "$ROOT/scripts/doctor.sh"

if [ ! -d "$ROOT/.venv" ]; then
	python3 -m venv "$ROOT/.venv"
fi
# shellcheck disable=SC1091
. "$ROOT/.venv/bin/activate"
python3 -m pip install -U pip
python3 -m pip install -r "$ROOT/requirements.txt"

if command -v npm >/dev/null 2>&1; then
	(cd "$ROOT/clients/web" && npm install)
fi

build() {
	echo "build $1"
	/bin/sh "$1"
}

build "$ROOT/services/counters/cpp/build.sh"
build "$ROOT/services/counters/go/build.sh"
build "$ROOT/services/counters/rust/build.sh"
build "$ROOT/services/counters/boring-image-rectangles/build.sh"
build "$ROOT/services/counting/agree/cpp/build.sh"
build "$ROOT/services/counting/agree/go/build.sh"
build "$ROOT/services/counting/agree/rust/build.sh"
build "$ROOT/services/counting/shuffle/cpp/build.sh"
build "$ROOT/services/counting/shuffle/go/build.sh"
build "$ROOT/services/counting/shuffle/rust/build.sh"
build "$ROOT/services/observability/timer/go/build.sh"
build "$ROOT/services/observability/timer/rust/build.sh"
build "$ROOT/services/counting/http-go/build.sh"
build "$ROOT/services/counting/http-rust/build.sh"
build "$ROOT/services/registration/http-go/build.sh"
build "$ROOT/services/registration/http-rust/build.sh"
build "$ROOT/services/capture/http-go/build.sh"
build "$ROOT/services/capture/http-rust/build.sh"
build "$ROOT/services/audit/http-go/build.sh"
build "$ROOT/services/audit/http-rust/build.sh"
build "$ROOT/services/load/go/build.sh"
build "$ROOT/services/ledger-audit/go/build.sh"
build "$ROOT/services/ssl-platform/go/build.sh"

echo "tls  zte-ssl-platform"
"$ROOT/services/ssl-platform/go/build/zte-ssl-platform" >/dev/null

if [ "$WITH_FABRIC" -eq 1 ]; then
	echo "fabric fetch+up (lab, not production)"
	/bin/sh "$ROOT/infra/fabric/native/fetch.sh"
	/bin/sh "$ROOT/infra/fabric/native/up.sh"
fi

if [ "$NO_TEST" -eq 1 ]; then
	echo "bootstrap ok (tests skipped)"
	exit 0
fi

echo "pytest"
python3 -m pytest
if command -v npm >/dev/null 2>&1; then
	(cd "$ROOT/clients/web" && npm test)
fi
echo "bootstrap ok"
