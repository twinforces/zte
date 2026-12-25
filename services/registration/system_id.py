"""Which occupancy binaries this host would count with. Public, no PIV."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

COUNTERS = (
    {
        "name": "zte-counter-cpp",
        "language": "C++",
        "source": "services/counters/cpp/counter.cpp",
        "binary": "services/counters/cpp/build/zte-counter-cpp",
    },
    {
        "name": "zte-counter-go",
        "language": "Go",
        "source": "services/counters/go/main.go",
        "binary": "services/counters/go/build/zte-counter-go",
    },
    {
        "name": "zte-counter-rust",
        "language": "Rust",
        "source": "services/counters/rust/src/main.rs",
        "binary": "services/counters/rust/target/release/zte-counter-rust",
    },
)


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def occupancy_counters(root: Path | None = None) -> list[dict]:
    base = root or ROOT
    rows = []
    for spec in COUNTERS:
        rows.append(
            {
                "name": spec["name"],
                "language": spec["language"],
                "source_sha256": sha256_file(base / spec["source"]),
                "binary_sha256": sha256_file(base / spec["binary"]),
            }
        )
    return rows
