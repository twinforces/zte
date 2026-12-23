#!/usr/bin/env python3
"""Write kitchen PNGs that dual-scan must disagree on."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "capture"))
sys.path.insert(0, str(ROOT / "services" / "ballot-production"))

from hand_marks import write_fixture_pngs  # noqa: E402

DEST = ROOT / "tests" / "harness" / "fixtures" / "scan_disagreement"


def main() -> None:
    written = write_fixture_pngs(DEST)
    for name, path in written.items():
        print(f"{name}\t{path.stat().st_size}")


if __name__ == "__main__":
    main()
