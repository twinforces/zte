"""SubmitObserverReport: dual-party evidence. Bulletin is counts, not the story."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from board import MemoryBulletinBoard
from observability import MemoryObservabilityDriver
from uuidv7 import uuid_version

_APP = Path(__file__).resolve().parents[2] / "services" / "audit" / "app.py"


def _create_app():
    spec = importlib.util.spec_from_file_location("zte_audit_app", _APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict):
    return client.post(f"/commands/{name}", json={"body": body})


def test_submit_observer_report_command_meter_omits_precinct() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    pid = "p-should-not-appear"
    r = _cmd(
        client,
        "SubmitObserverReport",
        {"precinct_id": pid, "party_id": "party-a", "text": "note"},
    )
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "command.SubmitObserverReport" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert pid not in blob
    assert "party-a" not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_observer_report_index_query_meter_omits_precinct_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    pid = "p-should-not-appear"
    client.get("/queries/ObserverReportIndex", params={"id": pid})
    names = [c["name"] for c in obs.counts]
    assert "query.ObserverReportIndex" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert pid not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_hard_delete_and_xml_forbidden() -> None:
    client = TestClient(_create_app()())
    bad = _cmd(client, "EraseVoter", {"id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = client.post(
        "/commands/SubmitObserverReport",
        content=b"<report/>",
        headers={"Content-Type": "application/xml"},
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"


def test_dual_party_reports_bulletin_hides_text() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(bulletin=bb))
    secret = "Alice saw extra ballots in the blue bin"
    a = _cmd(
        client,
        "SubmitObserverReport",
        {
            "precinct_id": "p1",
            "party_id": "party-a",
            "text": secret,
        },
    )
    assert a.status_code == 200, a.text
    rec = a.json()["body"]
    assert rec["@type"] == "ZTE.ObserverReport"
    assert uuid_version(rec["id"]) == 7
    assert rec["text"] == secret
    b = _cmd(
        client,
        "SubmitObserverReport",
        {
            "precinct_id": "p1",
            "party_id": "party-b",
            "text": "Disagree: bin was empty",
        },
    )
    assert b.status_code == 200
    listed = bb.latest("ZTE.ObserverReportIndex")
    assert listed is not None
    assert listed["@type"] == "ZTE.ObserverReportIndex"
    assert listed["report_count"] == 2
    parties = {row["party_id"]: row["count"] for row in listed["rows"]}
    assert parties == {"party-a": 1, "party-b": 1}
    blob = str(listed)
    assert secret not in blob
    assert "Alice" not in blob
    assert "Disagree" not in blob
    q = client.get("/queries/ObserverReportIndex")
    assert q.status_code == 200
    body = q.json()["body"]
    assert body["@type"] == "ZTE.ObserverReportIndex"
    assert body["report_count"] == 2
    assert secret not in str(body)
    assert "Alice" not in str(body)
    one = client.get("/queries/ObserverReportIndex", params={"id": "p1"})
    assert one.status_code == 200
    assert one.json()["body"]["report_count"] == 2
    missing = client.get("/queries/ObserverReportIndex", params={"id": "p-none"})
    assert missing.status_code == 404
    h = client.get("/health").json()
    assert h["service"] == "audit"
    assert h["reports"] == 2


def test_missing_fields_and_not_a_veto() -> None:
    client = TestClient(_create_app()())
    miss = _cmd(client, "SubmitObserverReport", {"precinct_id": "p1"})
    assert miss.status_code == 400
    mulligan = _cmd(client, "TriggerMulligan", {"reason": "observer said so"})
    assert mulligan.status_code == 404
