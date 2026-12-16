"""Sloppy one-per-Unicode-group allow-list. Example glyphs are not the law."""

from __future__ import annotations

from emoji_designer import (
    SLOPPY_EXAMPLE_ALLOW_LIST,
    allow_list_errors,
    sequence_errors,
)
from emoji_groups import group_of


def test_example_list_is_one_per_group() -> None:
    assert allow_list_errors(SLOPPY_EXAMPLE_ALLOW_LIST) == []
    groups = [group_of(g) for g in SLOPPY_EXAMPLE_ALLOW_LIST]
    assert None not in groups
    assert len(groups) == len(set(groups))


def test_two_smiles_violate_one_per_group() -> None:
    err = allow_list_errors(["😀", "🙁"])
    assert any(e["code"] == "one_per_group" for e in err)
    assert group_of("😀") == group_of("🙁") == "Smileys & Emotion"


def test_two_animals_same() -> None:
    err = allow_list_errors(["🦊", "🐘"])
    assert any(e["code"] == "one_per_group" and e["group"] == "Animals & Nature" for e in err)


def test_skin_tone_rejected() -> None:
    err = allow_list_errors(["👋🏻"])
    assert any(e["code"] == "skin_tone" for e in err)


def test_off_list_sequence() -> None:
    err = sequence_errors(
        [
            {
                "candidate_id": "dan",
                "party_id": "a",
                "sequence": ["🦊", "😀"],
            }
        ],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph={"a": "🦊"},
    )
    assert any(e["code"] == "off_list" for e in err)


def test_collision_is_fake_dan_sullivan() -> None:
    allow = SLOPPY_EXAMPLE_ALLOW_LIST
    err = sequence_errors(
        [
            {"candidate_id": "dan", "party_id": "a", "sequence": ["🦊", "💀"]},
            {"candidate_id": "fake-dan", "party_id": "a", "sequence": ["🦊", "💀"]},
        ],
        allow,
        party_glyph={"a": "🦊"},
    )
    assert any(e["code"] == "collision" for e in err)


def test_unique_sequences_ok() -> None:
    allow = SLOPPY_EXAMPLE_ALLOW_LIST
    err = sequence_errors(
        [
            {"candidate_id": "dan", "party_id": "a", "sequence": ["🦊", "💀"]},
            {"candidate_id": "other", "party_id": "a", "sequence": ["🦊", "🎃"]},
        ],
        allow,
        party_glyph={"a": "🦊"},
    )
    assert err == []


def test_party_slot_must_match() -> None:
    err = sequence_errors(
        [{"candidate_id": "dan", "party_id": "a", "sequence": ["💀", "🦊"]}],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph={"a": "🦊"},
    )
    assert any(e["code"] == "party_slot" for e in err)
