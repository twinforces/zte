"""Lab allow-list is grok.com disambiguation glyphs. Example is not the law."""

from __future__ import annotations

from emoji_designer import (
    LAB_PARTY_GLYPHS,
    SLOPPY_EXAMPLE_ALLOW_LIST,
    allow_list_errors,
    sequence_errors,
)
from emoji_groups import group_of
from lane_county_proof import stamp_designer_fields


def test_example_list_is_fully_qualified() -> None:
    assert allow_list_errors(SLOPPY_EXAMPLE_ALLOW_LIST) == []
    groups = [group_of(g) for g in SLOPPY_EXAMPLE_ALLOW_LIST]
    assert None not in groups
    assert len(SLOPPY_EXAMPLE_ALLOW_LIST) == len(set(SLOPPY_EXAMPLE_ALLOW_LIST))


def test_two_smiles_violate_one_per_group() -> None:
    err = allow_list_errors(["😀", "🙁"])
    assert any(e["code"] == "one_per_group" for e in err)
    assert group_of("😀") == group_of("🙁") == "Smileys & Emotion"


def test_two_distinct_animals_ok() -> None:
    assert allow_list_errors(["🐴", "🐘"]) == []
    assert LAB_PARTY_GLYPHS["DEM"] == "🐴"
    assert LAB_PARTY_GLYPHS["REP"] == "🐘"


def test_dem_rep_party_slots() -> None:
    err = sequence_errors(
        [{"candidate_id": "ada", "party_id": "DEM", "sequence": ["🐘", "🍎"]}],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph=LAB_PARTY_GLYPHS,
    )
    assert any(e["code"] == "party_slot" for e in err)
    ok = sequence_errors(
        [
            {"candidate_id": "ada", "party_id": "DEM", "sequence": ["🐴", "🍎"]},
            {"candidate_id": "bob", "party_id": "REP", "sequence": ["🐘", "⚽"]},
        ],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph=LAB_PARTY_GLYPHS,
    )
    assert ok == []


def test_lane_stamp_pins_dem_donkey_and_rep_elephant() -> None:
    out = stamp_designer_fields(
        [
            {
                "name": "US Senate D",
                "kind": "candidate_office",
                "vote_for": 1,
                "primary_party": "Democrat",
                "options": [{"name": "Ada", "party": "Democrat"}],
            },
            {
                "name": "US Senate R",
                "kind": "candidate_office",
                "vote_for": 1,
                "primary_party": "Republican",
                "options": [{"name": "Bob", "party": "Republican"}],
            },
        ]
    )
    assert out[0]["options"][0]["party_id"] in {"DEM", "d"}
    assert out[1]["options"][0]["party_id"] in {"REP", "r"}
    assert out[0]["options"][0]["sequence"] == []
    assert out[1]["options"][0]["sequence"] == []


def test_stamp_sequences_only_when_names_are_similar() -> None:
    out = stamp_designer_fields(
        [
            {
                "name": "Mayor",
                "kind": "candidate_office",
                "vote_for": 1,
                "options": [
                    {"name": "Dan Sullivan", "party": "Democrat"},
                    {"name": "Fake Dan Sullivan", "party": "Democrat"},
                    {"name": "Ada Lovelace", "party": "Republican"},
                ],
            }
        ]
    )
    seqs = {o["name"]: o["sequence"] for o in out[0]["options"]}
    assert seqs["Dan Sullivan"][0] == "🐴"
    assert seqs["Fake Dan Sullivan"][0] == "🐴"
    assert seqs["Dan Sullivan"] != seqs["Fake Dan Sullivan"]
    assert seqs["Ada Lovelace"] == []


def test_skin_tone_rejected() -> None:
    err = allow_list_errors(["👋🏻"])
    assert any(e["code"] == "skin_tone" for e in err)


def test_off_list_sequence() -> None:
    err = sequence_errors(
        [
            {
                "candidate_id": "dan",
                "party_id": "a",
                "sequence": ["🐴", "😀"],
            }
        ],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph={"a": "🐴"},
    )
    assert any(e["code"] == "off_list" for e in err)


def test_collision_is_fake_dan_sullivan() -> None:
    allow = SLOPPY_EXAMPLE_ALLOW_LIST
    err = sequence_errors(
        [
            {"candidate_id": "dan", "party_id": "a", "sequence": ["🐴", "🍎"]},
            {"candidate_id": "fake-dan", "party_id": "a", "sequence": ["🐴", "🍎"]},
        ],
        allow,
        party_glyph={"a": "🐴"},
    )
    assert any(e["code"] == "collision" for e in err)


def test_distinct_names_may_omit_sequence() -> None:
    err = sequence_errors(
        [
            {
                "candidate_id": "ada",
                "contest_id": "mayor",
                "name": "Ada Lovelace",
                "party_id": "a",
                "sequence": [],
            },
            {
                "candidate_id": "dan",
                "contest_id": "mayor",
                "name": "Dan Sullivan",
                "party_id": "a",
                "sequence": [],
            },
        ],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph={"a": "🐴"},
    )
    assert err == []


def test_similar_names_need_sequence() -> None:
    err = sequence_errors(
        [
            {
                "candidate_id": "dan",
                "contest_id": "mayor",
                "name": "Dan Sullivan",
                "party_id": "a",
                "sequence": [],
            },
            {
                "candidate_id": "fake-dan",
                "contest_id": "mayor",
                "name": "Fake Dan Sullivan",
                "party_id": "a",
                "sequence": [],
            },
        ],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph={"a": "🐴"},
    )
    assert any(e["code"] == "need_sequence" for e in err)


def test_similar_names_ok_with_unique_sequences() -> None:
    err = sequence_errors(
        [
            {
                "candidate_id": "dan",
                "contest_id": "mayor",
                "name": "Dan Sullivan",
                "party_id": "a",
                "sequence": ["🐴", "🍎"],
            },
            {
                "candidate_id": "fake-dan",
                "contest_id": "mayor",
                "name": "Fake Dan Sullivan",
                "party_id": "a",
                "sequence": ["🐴", "⚽"],
            },
        ],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph={"a": "🐴"},
    )
    assert err == []


def test_same_last_name_other_contest_does_not_force() -> None:
    err = sequence_errors(
        [
            {
                "candidate_id": "dan",
                "contest_id": "mayor",
                "name": "Dan Sullivan",
                "sequence": [],
            },
            {
                "candidate_id": "pat",
                "contest_id": "parks",
                "name": "Pat Sullivan",
                "sequence": [],
            },
        ],
        SLOPPY_EXAMPLE_ALLOW_LIST,
    )
    assert err == []


def test_unique_sequences_ok() -> None:
    allow = SLOPPY_EXAMPLE_ALLOW_LIST
    err = sequence_errors(
        [
            {"candidate_id": "dan", "party_id": "a", "sequence": ["🐴", "🍎"]},
            {"candidate_id": "other", "party_id": "a", "sequence": ["🐴", "⚽"]},
        ],
        allow,
        party_glyph={"a": "🐴"},
    )
    assert err == []


def test_party_slot_must_match() -> None:
    err = sequence_errors(
        [{"candidate_id": "dan", "party_id": "a", "sequence": ["🍎", "🐴"]}],
        SLOPPY_EXAMPLE_ALLOW_LIST,
        party_glyph={"a": "🐴"},
    )
    assert any(e["code"] == "party_slot" for e in err)
