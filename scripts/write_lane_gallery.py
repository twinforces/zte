#!/usr/bin/env python3
"""Write docs/demo/lane nested ballot pages from the vendored E-019 catalogs."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "ballot-production"))

from lane_gallery import write_lane_gallery  # noqa: E402


def main() -> int:
    dest = write_lane_gallery()
    print(dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
