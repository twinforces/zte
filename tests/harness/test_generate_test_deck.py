"""GenerateTestDeck issues ordinary sheets. The scanner is not told they are tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from http_helpers import cmd, commit_cmd


def test_tagging_the_scanner_is_refused() -> None:
    client = TestClient(create_app(":memory:"))
    tagged = cmd(
        client,
        "GenerateTestDeck",
        "gov",
        {"precinct_id": "p1", "count": 2, "tag_scanner": True},
    )
    assert tagged.status_code == 400
    assert tagged.json()["code"] == "scanner_must_stay_blind"


def test_deck_issues_ordinary_sheets_without_a_test_flag() -> None:
    client = TestClient(create_app(":memory:"))
    denied = cmd(
        client,
        "GenerateTestDeck",
        "party-a",
        {"precinct_id": "p1", "count": 2, "pattern": "zero"},
    )
    assert denied.status_code == 403
    out = commit_cmd(
        client,
        "GenerateTestDeck",
        {"precinct_id": "p1", "count": 2, "pattern": "zero"},
    )
    assert out["scanner_blind"] is True
    assert out["count"] == 2
    assert "test" not in out
    for sheet in out["sheets"]:
        assert "test" not in sheet
        assert "person_id" not in sheet
        assert sheet["printed_from"] == "precinct"
        assert sheet["printed_code"]
    listed = client.get(
        "/queries/TestDeck",
        params={"id": out["deck_id"]},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert listed.status_code == 200
    body = listed.json()["body"]
    assert body["scanner_blind"] is True
    assert [s["printed_code"] for s in body["sheets"]] == [
        s["printed_code"] for s in out["sheets"]
    ]
