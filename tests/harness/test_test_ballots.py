"""Arbitrary test ballots: clone-name candidates and public-domain measures."""

from __future__ import annotations

from fastapi.testclient import TestClient

from clone_names import CLONE_NAMES
from http_helpers import cmd, commit_cmd
from layout import layout_ballot
from measure_lines import MEASURE_LINES
from test_ballots import arbitrary_test_ballot
from wire_fixtures import fixture_suite


def test_measure_catalog_is_public_domain_bits() -> None:
    assert len(MEASURE_LINES) >= 80
    assert "To be, or not to be, that is the question" in MEASURE_LINES
    assert "I wandered lonely as a cloud" in MEASURE_LINES
    assert "Quoth the Raven, \"Nevermore\"" in MEASURE_LINES


def test_arbitrary_ballot_mixes_offices_and_initiatives() -> None:
    spec = arbitrary_test_ballot(
        offices=1,
        candidates_per_office=2,
        initiatives=2,
        propositions=1,
        seed=7,
    )
    kinds = [c["kind"] for c in spec["contests"]]
    assert kinds.count("candidate_office") == 1
    assert kinds.count("initiative") == 2
    assert kinds.count("proposition") == 1
    people = [
        o["name"]
        for c in spec["contests"]
        if c["kind"] == "candidate_office"
        for o in c["options"]
    ]
    assert all(p in CLONE_NAMES for p in people)
    titles = [
        c["name"]
        for c in spec["contests"]
        if c["kind"] in ("initiative", "proposition")
    ]
    assert all(t in MEASURE_LINES for t in titles)
    assert len(set(titles)) == 3
    book, errors = layout_ballot(spec)
    assert errors == []
    suite = fixture_suite(book, {c["id"]: 1 for c in spec["contests"]})
    assert suite
    ovals = {r["option_id"] for f in book["faces"] for r in f["selection_regions"]}
    # 2 candidates + 3 measures * 2 yes/no
    assert len(ovals) == 8


def test_blank_initiative_gets_a_poem_line(client: TestClient) -> None:
    denied = cmd(
        client,
        "DefineContest",
        "gov",
        {"kind": "candidate_office"},
    )
    assert denied.status_code == 400
    r = commit_cmd(client, "DefineContest", {"kind": "initiative"})
    assert r["name"] in MEASURE_LINES
    q = client.get(
        "/queries/NextMeasureLine",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert q.status_code == 200, q.text
    body = q.json()["body"]
    assert body["name"] in MEASURE_LINES
    assert body["name"] != r["name"]
