"""Kitchen camera PNGs are a capture test set. Not occupancy fixtures."""

from __future__ import annotations

import json
from pathlib import Path

from object_store import sha256_hex

KITCHEN_DIR = Path(__file__).resolve().parent / "kitchen"
MANIFEST_NAME = "manifest.json"


def kitchen_dir() -> Path:
    return KITCHEN_DIR


def load_manifest(dest: Path | None = None) -> dict:
    path = (dest or KITCHEN_DIR) / MANIFEST_NAME
    if not path.is_file():
        return {"@type": "ZTE.KitchenScanSet", "captures": []}
    return json.loads(path.read_text())


def write_kitchen_set(
    dest: Path,
    *,
    captures: list[dict],
    png_by_sha: dict[str, bytes],
    image_set: dict | None = None,
    book: dict | None = None,
) -> dict:
    """Persist platen scans as named PNGs plus a manifest. Originals stay whole."""
    dest.mkdir(parents=True, exist_ok=True)
    png_dir = dest / "png"
    png_dir.mkdir(exist_ok=True)
    rows = []
    for cap in captures:
        sha = cap.get("png_sha256") or ""
        blob = png_by_sha.get(sha)
        if not blob:
            raise KeyError(sha)
        digest = sha256_hex(blob)
        if digest != sha:
            raise ValueError("png_sha256 does not match bytes")
        rel = f"png/{sha}.png"
        (dest / rel).write_bytes(blob)
        row = {
            "png_sha256": sha,
            "path": rel,
            "scanner_role": cap.get("scanner_role") or "a",
            "captured_at": cap.get("captured_at"),
            "device_id": cap.get("device_id"),
        }
        rows.append(row)
    man = {
        "@type": "ZTE.KitchenScanSet",
        "note": "Camera PNGs from the kitchen platen. Not the occupancy fixture suite.",
        "captures": rows,
        "count": len(rows),
        "image_set": image_set,
    }
    if book is not None:
        (dest / "book.json").write_text(json.dumps(book, indent=2) + "\n")
        man["book_path"] = "book.json"
    (dest / MANIFEST_NAME).write_text(json.dumps(man, indent=2) + "\n")
    return man


def load_pngs(dest: Path | None = None) -> list[tuple[dict, bytes]]:
    dest = dest or KITCHEN_DIR
    man = load_manifest(dest)
    out = []
    for row in man.get("captures") or []:
        blob = (dest / row["path"]).read_bytes()
        out.append((row, blob))
    return out
