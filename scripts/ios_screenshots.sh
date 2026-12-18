#!/bin/sh
# Simulator stills of the iOS ACK/board. No App Store. No signing.
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
PROJ="$ROOT/clients/ios/ZTE.xcodeproj"
DD="${ZTE_IOS_DERIVED:-$ROOT/clients/ios/.derived}"
DEST="${ZTE_IOS_DEST:-platform=iOS Simulator,name=iPhone 16,OS=18.5}"
BUNDLE=org.twinforces.zte.ios
SHOTS="$ROOT/docs/demo/shots"

mkdir -p "$SHOTS" "$DD"

xcodebuild -project "$PROJ" -scheme ZTE -configuration Debug \
	-sdk iphonesimulator \
	-destination "$DEST" \
	-derivedDataPath "$DD" \
	CODE_SIGNING_ALLOWED=NO \
	CODE_SIGNING_REQUIRED=NO \
	build

APP="$(find "$DD/Build/Products" -name ZTE.app -type d | head -n 1)"
if [ -z "$APP" ]; then
	echo "ZTE.app not found under $DD" >&2
	exit 1
fi

# Prefer the OS in DEST (default 18.5). Skip Plus/Pro/16e.
OS_VER="$(printf '%s\n' "$DEST" | sed -n 's/.*OS=\([0-9.]*\).*/\1/p')"
UDID="$(python3 - "$OS_VER" <<'PY'
import re, subprocess, sys
want_os = sys.argv[1] or "18.5"
out = subprocess.check_output(["xcrun", "simctl", "list", "devices", "available"], text=True)
cur_os = None
for line in out.splitlines():
    m = re.match(r"-- iOS ([0-9.]+) --", line)
    if m:
        cur_os = m.group(1)
        continue
    if cur_os != want_os:
        continue
    if "iPhone 16 (" in line and "Pro" not in line and "Plus" not in line:
        u = re.search(r"\(([A-F0-9-]{36})\)", line)
        if u:
            print(u.group(1))
            break
PY
)"
if [ -z "$UDID" ]; then
	echo "no iPhone 16 simulator" >&2
	exit 1
fi
xcrun simctl boot "$UDID" 2>/dev/null || true
xcrun simctl bootstatus "$UDID" -b
xcrun simctl install "$UDID" "$APP"

snap() {
	flag=$1
	out=$2
	xcrun simctl terminate "$UDID" "$BUNDLE" 2>/dev/null || true
	xcrun simctl launch "$UDID" "$BUNDLE" "$flag"
	sleep 2
	xcrun simctl io "$UDID" screenshot "$out"
	echo "wrote $out"
}

snap --screenshot-board "$SHOTS/ios-public-board.png"
snap --screenshot-ack "$SHOTS/ios-ack.png"
snap --screenshot-canary "$SHOTS/ios-canary.png"
echo "ios screenshots ok"
