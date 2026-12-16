#!/usr/bin/env python3
"""Generate static API docs from the OpenAPI YAML.

Why this file, not FastAPI autogen: the contract in
docs/contracts/openapi/zte-cqrs.yaml is the spec. CI runs this on every
push so docs cannot silently drift. FastAPI /docs loads the same YAML.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs" / "contracts" / "openapi" / "zte-cqrs.yaml"
OUT = ROOT / "docs" / "api" / "index.html"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if OUT would change")
    args = parser.parse_args()
    if not SPEC.is_file():
        print("missing", SPEC, file=sys.stderr)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    before = OUT.read_bytes() if OUT.is_file() else None
    cmd = [
        "npx",
        "--yes",
        "@redocly/cli@1.34.2",
        "build-docs",
        str(SPEC),
        "--output",
        str(OUT),
    ]
    print(" ".join(cmd))
    subprocess.check_call(cmd, cwd=ROOT)
    after = OUT.read_bytes()
    if args.check and before is not None and before != after:
        print("docs/api/index.html is stale; re-run scripts/generate_api_docs.py", file=sys.stderr)
        return 1
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
