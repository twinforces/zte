"""In-person outing needs voter→U then U→scan. The join is throttled."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from join_throttle import JoinThrottle, find_issued

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location(
        "zte_capture_app_join_throttle", _CAPTURE_APP
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict, actor: str = "gov"):
    return client.post(
        f"/commands/{name}",
        json={"meta": {"actor_key_id": actor}, "body": body},
    )


def _issue(client: TestClient, person: str, printed: str) -> None:
    assert _cmd(client, "RecordCheckIn", {"person_id": person}).status_code == 200
    r = _cmd(
        client,
        "RecordBallotIssued",
        {"person_id": person, "printed_code": printed},
    )
    assert r.status_code == 200, r.text


def _join(client: TestClient, key: str, actor: str = "gov"):
    return client.get(
        "/queries/VoterSheetJoin",
        params={"id": key},
        headers={"X-ZTE-Actor-Key-Id": actor},
    )


def test_find_issued_matches_person_or_u() -> None:
    rows = [
        {"person_id": "ann", "printed_code": "Ua"},
        {"person_id": "bob", "printed_code": "Ub"},
    ]
    assert find_issued(rows, "ann")["printed_code"] == "Ua"
    assert find_issued(rows, "Ub")["person_id"] == "bob"
    assert find_issued(rows, "nope") is None


def test_throttle_trips_after_limit() -> None:
    clock = {"t": 0.0}
    gate = JoinThrottle(limit=2, now=lambda: clock["t"])
    assert gate.allow("gov")[0] is True
    assert gate.allow("gov")[0] is True
    ok, hits = gate.allow("gov")
    assert ok is False
    assert hits == 2
    assert gate.allow("party-a")[0] is True
    clock["t"] = 3601.0
    assert gate.allow("gov")[0] is True


def test_voter_sheet_join_is_throttled_and_detected() -> None:
    create = _capture_create_app()
    client = TestClient(create())
    client.app.state.join_throttle = JoinThrottle(limit=2)
    _issue(client, "ann", "Ua")
    _issue(client, "bob", "Ub")
    _issue(client, "cara", "Uc")
    denied = client.get("/queries/VoterSheetJoin", params={"id": "ann"})
    assert denied.status_code == 401
    a = _join(client, "ann")
    assert a.status_code == 200, a.text
    body = a.json()["body"]
    assert body["@type"] == "ZTE.VoterSheetJoin"
    assert body["person_id"] == "ann"
    assert body["printed_code"] == "Ua"
    assert body["channel"] == "precinct"
    assert _join(client, "Ub").status_code == 200
    third = _join(client, "cara")
    assert third.status_code == 429
    assert third.json()["code"] == "join_throttled"
    listed = client.get("/queries/JoinThrottleEvent")
    assert listed.status_code == 200
    events = listed.json()["body"]["events"]
    assert events
    assert events[-1]["@type"] == "ZTE.JoinThrottleEvent"
    assert events[-1]["actor_key_id"] == "gov"
    assert events[-1]["limit"] == 2
    assert "printed_code" not in events[-1]
    assert "person_id" not in events[-1]
    board = client.app.state.bulletin
    inner = getattr(board, "inner", board)
    pub = inner.latest("ZTE.JoinThrottleEvent")
    assert pub["actor_key_id"] == "gov"
    other = _join(client, "cara", actor="party-a")
    assert other.status_code == 200
    images = client.get("/queries/ImageSet").json()["body"]
    assert "person_id" not in str(images)
