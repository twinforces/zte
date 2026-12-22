"""Unnamed clones get Elasticsearch-era comic-book labels. Not legal ballot names."""

from __future__ import annotations

from fastapi.testclient import TestClient

from clone_names import CLONE_NAMES, next_clone_name
from http_helpers import cmd, commit_cmd
from wire_fixtures import fixture_suite
from layout import layout_ballot
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST


def test_catalog_is_the_elasticsearch_era_list() -> None:
    assert len(CLONE_NAMES) == 2825
    assert "Iron Man" in CLONE_NAMES
    assert "Loki" in CLONE_NAMES
    assert "Red Skull" in CLONE_NAMES


def test_next_clone_name_skips_used() -> None:
    used = set(CLONE_NAMES) - {"Loki"}
    assert next_clone_name(used, rng=__import__("random").Random(0)) == "Loki"


def test_define_option_without_name_gets_a_clone(client: TestClient) -> None:
    cid = commit_cmd(
        client,
        "DefineContest",
        {"name": "Mayor", "kind": "candidate_office", "vote_for": 1},
    )["contest_id"]
    a = commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": cid,
            "party_id": "a",
            "sequence": ["🐴", "🍎"],
        },
    )
    b = commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": cid,
            "party_id": "a",
            "sequence": ["🐴", "⚽"],
        },
    )
    assert a["name"] in CLONE_NAMES
    assert b["name"] in CLONE_NAMES
    assert a["name"] != b["name"]
    denied = cmd(
        client,
        "NextCloneName",
        "party-a",
        {},
    )
    # NextCloneName is a query, not a command.
    assert denied.status_code == 404
    q = client.get(
        "/queries/NextCloneName",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert q.status_code == 200, q.text
    body = q.json()["body"]
    assert body["name"] in CLONE_NAMES
    assert body["name"] not in {a["name"], b["name"]}
    assert body["catalog_size"] == 2825


def test_wire_fixtures_wear_clone_names() -> None:
    book, errors = layout_ballot(
        {
            "ballot_style_id": "style-clone",
            "printed_code": "U-CLONE-1",
            "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
            "party_glyph": {"a": "🐴"},
            "contests": [
                {
                    "id": "mayor",
                    "name": "Mayor",
                    "options": [
                        {
                            "id": "dan",
                            "name": "Dan Sullivan",
                            "party_id": "a",
                            "sequence": ["🐴", "🍎"],
                        },
                        {
                            "id": "ada",
                            "name": "Ada Lovelace",
                            "party_id": "a",
                            "sequence": ["🐴", "⚽"],
                        },
                    ],
                }
            ],
        }
    )
    assert errors == []
    suite = fixture_suite(book, {"mayor": 1})
    labels = [fx["clone_name"] for fx in suite]
    assert len(labels) == len(set(labels))
    assert set(labels) <= set(CLONE_NAMES)
