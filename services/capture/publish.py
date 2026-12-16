"""Public image set: canonical PNGs only. Originals stay permissioned."""

from __future__ import annotations


def substitution_for(subs: list[dict], original_sha: str) -> dict | None:
    for s in reversed(subs):
        if s.get("original_png_sha256") == original_sha:
            return s
    return None


def published_image_set(
    commitments: list[dict],
    substitutions: list[dict],
    *,
    as_of: str,
    image_set_id: str,
) -> dict:
    """Snapshot for the bulletin board. Hashes of originals, bytes of cleaned only."""
    if not commitments:
        raise ValueError("nothing_to_publish")
    sheets = []
    missing = []
    for c in commitments:
        orig = c.get("png_sha256") or ""
        sub = substitution_for(substitutions, orig)
        if not sub:
            missing.append(c.get("pair_id") or orig)
            continue
        sheets.append(
            {
                "pair_id": c.get("pair_id"),
                "cleaned_png_sha256": sub["cleaned_png_sha256"],
                "original_png_sha256": orig,
                "committed_at": c.get("committed_at"),
            }
        )
    if missing:
        raise ValueError("missing_substitution")
    return {
        "@type": "ZTE.PublishedImageSet",
        "as_of": as_of,
        "image_set_id": image_set_id,
        "sheets": sheets,
    }
