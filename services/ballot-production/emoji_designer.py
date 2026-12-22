"""Designer reject for official emoji sequences.

Lab example is a grok.com practical disambiguation set (high-contrast
silhouettes). Exact members are still a jurisdiction 3-of-5 publication;
SLOPPY_EXAMPLE_ALLOW_LIST is an example, not the law. Two Smileys & Emotion
glyphs still cannot share a list (😀 and 🙁). Other Unicode groups may
share the list when the shapes are distinct.
"""

from __future__ import annotations

from emoji_groups import SKIP_GROUPS, group_of, has_skin_tone

# Labeled example from grok.com practical disambiguation. Not the law.
# 🐴 is the donkey stand-in for Democrats (the set used horse-face, not 🫏).
# 🐘 is Republicans. Slot 0 for those parties; not a builtin national table.
LAB_PARTY_GLYPHS = {
    "DEM": "🐴",
    "d": "🐴",
    "REP": "🐘",
    "r": "🐘",
}

SLOPPY_EXAMPLE_ALLOW_LIST = (
    "🐴",
    "🐘",
    "🔺",
    "🔶",
    "🔷",
    "⬛",
    "⬜",
    "⭐",
    "🚗",
    "🚀",
    "🏠",
    "🌳",
    "🍎",
    "🍕",
    "⚽",
    "🔥",
    "💧",
    "⚡",
    "❄️",
    "🔑",
    "💡",
    "🧭",
    "🧩",
    "🧿",
    "🗿",
    "🐶",
    "🐱",
    "🐸",
    "🐙",
    "🦋",
    "🐢",
    "🦕",
    "🎭",
    "🎯",
    "🛡️",
)


def _err(code: str, message: str, **extra) -> dict:
    body = {"code": code, "message": message}
    body.update(extra)
    return body


def allow_list_errors(glyphs: list[str] | tuple[str, ...]) -> list[dict]:
    errors: list[dict] = []
    seen_group: dict[str, str] = {}
    seen_glyph: set[str] = set()
    for g in glyphs:
        if g in seen_glyph:
            errors.append(_err("duplicate_glyph", "glyph listed twice", glyph=g))
            continue
        seen_glyph.add(g)
        cat = group_of(g)
        if cat is None:
            errors.append(
                _err(
                    "unknown_glyph",
                    "not a fully-qualified Unicode emoji 16.0 glyph",
                    glyph=g,
                )
            )
            continue
        if cat in SKIP_GROUPS:
            errors.append(
                _err("skip_group", "Component is not a ballot category", glyph=g, group=cat)
            )
            continue
        if has_skin_tone(g):
            errors.append(
                _err(
                    "skin_tone",
                    "skin-tone variants of the same silhouette are one glyph or none",
                    glyph=g,
                    group=cat,
                )
            )
            continue
        if cat == "Smileys & Emotion" and cat in seen_group:
            errors.append(
                _err(
                    "one_per_group",
                    "do not put two Smileys & Emotion glyphs on one allow-list",
                    glyph=g,
                    group=cat,
                    other=seen_group[cat],
                )
            )
            continue
        if cat not in seen_group:
            seen_group[cat] = g
    return errors


def sequence_errors(
    sequences: list[dict],
    allow_list: list[str] | tuple[str, ...],
    party_glyph: dict[str, str] | None = None,
) -> list[dict]:
    """sequences: {candidate_id, party_id, sequence: [glyph, ...]}"""
    errors: list[dict] = []
    errors.extend(allow_list_errors(allow_list))
    allowed = set(allow_list)
    seen: dict[tuple[str, ...], str] = {}
    for row in sequences:
        cid = row.get("candidate_id") or "?"
        seq = tuple(row.get("sequence") or [])
        if len(seq) < 2:
            errors.append(
                _err(
                    "too_short",
                    "sequence needs party slot and candidate slot",
                    candidate_id=cid,
                )
            )
            continue
        for g in seq:
            if g not in allowed:
                errors.append(
                    _err("off_list", "glyph not on the official allow-list", candidate_id=cid, glyph=g)
                )
        if len(set(seq)) != len(seq):
            errors.append(
                _err("repeat_in_sequence", "do not repeat a glyph inside one sequence", candidate_id=cid)
            )
        party_id = row.get("party_id")
        if party_glyph and party_id:
            expected = party_glyph.get(party_id)
            if expected and seq[0] != expected:
                errors.append(
                    _err(
                        "party_slot",
                        "slot 0 must be the party glyph",
                        candidate_id=cid,
                        party_id=party_id,
                    )
                )
        if seq in seen:
            errors.append(
                _err(
                    "collision",
                    "two candidates share the same full sequence",
                    candidate_id=cid,
                    other=seen[seq],
                )
            )
        else:
            seen[seq] = cid
    return errors
