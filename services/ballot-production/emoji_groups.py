"""Unicode emoji-test.txt group map.

Why this file: the sloppy distinctive rule is one fully-qualified glyph per
Unicode emoji *group* (Smileys, Animals, People, …). Groups come from Unicode,
not from a ZTE face chart.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

EMOJI_TEST = (
    Path(__file__).resolve().parents[2]
    / "third_party"
    / "unicode"
    / "emoji-test.txt"
)

# Skin-tone modifiers. A ballot silhouette should not be a Fitzpatrick twin.
FITZPATRICK = {chr(c) for c in range(0x1F3FB, 0x1F3FF + 1)}

SKIP_GROUPS = frozenset({"Component"})


@lru_cache(maxsize=1)
def glyph_groups() -> dict[str, str]:
    groups: dict[str, str] = {}
    group = ""
    for line in EMOJI_TEST.read_text(encoding="utf-8").splitlines():
        if line.startswith("# group:"):
            group = line.split(":", 1)[1].strip()
            continue
        if "; fully-qualified" not in line or "#" not in line or not group:
            continue
        glyph = line.split("#", 1)[1].strip().split()[0]
        groups[glyph] = group
    return groups


def group_of(glyph: str) -> str | None:
    return glyph_groups().get(glyph)


def has_skin_tone(glyph: str) -> bool:
    return any(ch in FITZPATRICK for ch in glyph)
