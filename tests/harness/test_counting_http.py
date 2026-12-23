"""Counting CQRS HTTP: RecordCounterReport, CounterAgreement, TriggerMulligan.

No XML. No silent average. Mulligan does not void a contest.
"""

from __future__ import annotations

import importlib.util
from copy import deepcopy
from pathlib import Path

from fastapi.testclient import TestClient

from board import MemoryBulletinBoard, bulletin_doc_id
from nist_out import canonical_sha256
from occupancy import MemoryOccupancy, occupancy_wires_doc
from observability import MemoryObservabilityDriver
from notify import MemoryNotificationDriver

_APP = Path(__file__).resolve().parents[2] / "services" / "counting" / "app.py"

WIRE = {
    "ballot_id": "U-FIX-1",
    "marks": [
        {"option_id": "ada", "state": "no_mark"},
        {"option_id": "dan", "state": "mark"},
    ],
}
HASHES = {
    "cvr_report_sha256": canonical_sha256({"cvr": "ok"}),
    "contest_result_sha256": canonical_sha256({"err": "ok"}),
    "interpretation_log_sha256": canonical_sha256({"log": "ok"}),
}


def _create_app():
    spec = importlib.util.spec_from_file_location("zte_counting_app", _APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict, headers: dict | None = None):
    return client.post(f"/commands/{name}", json={"body": body}, headers=headers)


def _report(counter_id: str, set_id: str = "set-1", *, flip: bool = False, hashes: bool = False):
    wire = deepcopy(WIRE)
    if flip:
        for m in wire["marks"]:
            if m["option_id"] == "dan":
                m["state"] = "no_mark"
    body: dict = {
        "counter_id": counter_id,
        "image_set_id": set_id,
        "wires": [wire],
    }
    if hashes:
        body.update(HASHES)
        if flip:
            body["cvr_report_sha256"] = canonical_sha256({"cvr": "cheat"})
    return body


def test_health_and_hard_delete_and_xml() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    h = client.get("/health").json()
    assert h["ok"] is True
    assert h["service"] == "counting"
    assert h["observability"] == "MemoryObservabilityDriver"
    assert h["notification"] == "NullNotificationDriver"
    bad = _cmd(client, "HardDeleteVoter", {"id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = client.post(
        "/commands/RecordCounterReport",
        content=b"<cvr/>",
        headers={"Content-Type": "application/xml"},
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"
    assert any(c["name"] == "get.health" for c in obs.counts)
    assert any(c["name"] == "command.HardDeleteVoter" for c in obs.counts)
    assert not any(c["name"] == "zte.http" for c in obs.counts)


def test_counting_put_agreed_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    assert _cmd(client, "RecordCounterReport", _report("rust")).status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "put_agreed.OccupancyDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob
    assert "publish.BulletinBoardDriver" in names


def test_record_counter_report_command_meter_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    r = _cmd(client, "RecordCounterReport", _report("cpp"))
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "command.RecordCounterReport" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob
    assert "cpp" not in blob


def test_occupancy_wires_query_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    assert _cmd(client, "RecordCounterReport", _report("rust")).status_code == 200
    r = client.get("/queries/OccupancyWires", params={"id": "set-1"})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.OccupancyWires" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob


def test_counter_agreement_query_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    assert _cmd(client, "RecordCounterReport", _report("rust")).status_code == 200
    r = client.get("/queries/CounterAgreement", params={"id": "set-1"})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.CounterAgreement" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob


def test_three_matching_occupancy_reports_agree() -> None:
    client = TestClient(_create_app()())
    assert _cmd(client, "RecordCounterReport", _report("cpp")).status_code == 200
    assert _cmd(client, "RecordCounterReport", _report("go")).status_code == 200
    third = _cmd(client, "RecordCounterReport", _report("rust"))
    assert third.status_code == 200, third.text
    assert third.json()["agreement"]["status"] == "agreed"
    q = client.get("/queries/CounterAgreement", params={"id": "set-1"})
    assert q.status_code == 200
    assert q.headers.get("Cache-Control") == "no-store"
    assert q.json()["body"]["@type"] == "ZTE.CounterAgreement"
    assert q.json()["body"]["status"] == "agreed"
    assert q.json()["body"]["counter_ids"] == ["cpp", "go", "rust"]
    assert q.json()["body"]["occupancy_sha256"] == occupancy_wires_doc(
        "set-1", [WIRE]
    )["wires_sha256"]
    assert "disagreement" not in q.json()
    wires = client.get("/queries/OccupancyWires", params={"id": "set-1"})
    assert wires.status_code == 200
    assert wires.json()["body"]["@type"] == "ZTE.OccupancyWires"
    assert wires.json()["body"]["wires"][0]["ballot_id"] == "U-FIX-1"
    assert wires.json()["body"]["wires_sha256"] == occupancy_wires_doc(
        "set-1", [WIRE]
    )["wires_sha256"]


def test_agreement_publishes_occupancy_on_bulletin() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(bulletin=bb))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    third = _cmd(client, "RecordCounterReport", _report("rust"))
    assert third.status_code == 200, third.text
    agr = bb.latest("ZTE.CounterAgreement")
    assert agr is not None
    assert agr["status"] == "agreed"
    occ = bb.latest("ZTE.OccupancyWires")
    assert occ is not None
    assert occ["image_set_id"] == "set-1"
    assert occ["wires"][0]["ballot_id"] == "U-FIX-1"
    assert occ["wires_sha256"] == occupancy_wires_doc("set-1", occ["wires"])["wires_sha256"]
    assert agr["occupancy_sha256"] == occ["wires_sha256"]
    assert occ["as_of"].endswith("Z")
    assert bb.latest("ZTE.CounterDisagreement") is None


def test_occupancy_tamper_query_error_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    missing = client.get("/queries/OccupancyTamper", params={"id": "set-tamper"})
    assert missing.status_code == 404
    names = [c["name"] for c in obs.counts]
    assert "query.OccupancyTamper" in names
    assert "query.OccupancyTamper.error" in names
    err = next(c for c in obs.counts if c["name"] == "query.OccupancyTamper.error")
    assert err["tags"]["status"] == "404"
    assert "id" not in err["tags"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-tamper" not in blob


def test_occupancy_tamper_query_ok_omits_set_id() -> None:
    occ = MemoryOccupancy()
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(occupancy=occ, observability=obs))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    assert _cmd(client, "RecordCounterReport", _report("rust")).status_code == 200
    flipped = {
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": "ada", "state": "mark"},
            {"option_id": "dan", "state": "no_mark"},
        ],
    }
    occ.put_agreed("set-1", [flipped])
    wires = client.get("/queries/OccupancyWires", params={"id": "set-1"})
    assert wires.status_code == 409
    listed = client.get("/queries/OccupancyTamper", params={"id": "set-1"})
    assert listed.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.OccupancyTamper" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob


def test_swapped_occupancy_after_agreement_is_tamper() -> None:
    occ = MemoryOccupancy()
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(occupancy=occ, bulletin=bb))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    assert _cmd(client, "RecordCounterReport", _report("rust")).status_code == 200
    flipped = {
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": "ada", "state": "mark"},
            {"option_id": "dan", "state": "no_mark"},
        ],
    }
    occ.put_agreed("set-1", [flipped])
    missing = client.get("/queries/OccupancyTamper", params={"id": "set-1"})
    assert missing.status_code == 404
    r = client.get("/queries/OccupancyWires", params={"id": "set-1"})
    assert r.status_code == 409
    assert r.json()["code"] == "occupancy_tamper"
    assert bb.latest("ZTE.OccupancyTamper")["image_set_id"] == "set-1"
    listed = client.get("/queries/OccupancyTamper", params={"id": "set-1"})
    assert listed.status_code == 200
    assert listed.json()["body"]["image_set_id"] == "set-1"
    again = client.get("/queries/OccupancyWires", params={"id": "set-1"})
    assert again.json()["body"]["detected_at"] == listed.json()["body"]["detected_at"]


def test_occupancy_tamper_official_alert_omits_set_id() -> None:
    occ = MemoryOccupancy()
    obs = MemoryObservabilityDriver()
    inner = MemoryNotificationDriver()
    client = TestClient(
        _create_app()(occupancy=occ, observability=obs, notification_driver=inner)
    )
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    assert _cmd(client, "RecordCounterReport", _report("rust")).status_code == 200
    flipped = {
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": "ada", "state": "mark"},
            {"option_id": "dan", "state": "no_mark"},
        ],
    }
    occ.put_agreed("set-1", [flipped])
    r = client.get("/queries/OccupancyWires", params={"id": "set-1"})
    assert r.status_code == 409
    assert inner.sent[-1]["payload"]["kind"] == "disagreement"
    assert "set-1" not in str(inner.sent[-1]["payload"])
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob
    again = client.get("/queries/OccupancyWires", params={"id": "set-1"})
    assert again.status_code == 409
    kinds = [s["payload"]["kind"] for s in inner.sent]
    assert kinds.count("disagreement") == 1


def test_occupancy_wires_sha256_is_order_independent() -> None:
    a = occupancy_wires_doc("set-1", [WIRE, {**WIRE, "ballot_id": "U-FIX-2"}])
    b = occupancy_wires_doc("set-1", [{**WIRE, "ballot_id": "U-FIX-2"}, WIRE])
    assert a["wires_sha256"] == b["wires_sha256"]
    flipped = occupancy_wires_doc(
        "set-1",
        [
            {
                "ballot_id": "U-FIX-1",
                "marks": [
                    {"option_id": "ada", "state": "mark"},
                    {"option_id": "dan", "state": "no_mark"},
                ],
            }
        ],
    )
    assert flipped["wires_sha256"] != occupancy_wires_doc("set-1", [WIRE])["wires_sha256"]


def test_flipped_occupancy_is_detected_no_average() -> None:
    client = TestClient(_create_app()())
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    third = _cmd(client, "RecordCounterReport", _report("rust", flip=True))
    assert third.status_code == 409
    ev = third.json()["body"]
    assert ev["@type"] == "ZTE.CounterDisagreement"
    assert "no silent average" in third.json()["message"]
    assert "winner" not in ev
    q = client.get("/queries/CounterAgreement", params={"id": "set-1"})
    assert q.status_code == 200
    assert q.json()["body"]["status"] == "disagreed"
    assert q.json()["disagreement"]["@type"] == "ZTE.CounterDisagreement"
    listed = client.get("/queries/CounterDisagreement", params={"id": "set-1"})
    assert listed.status_code == 200
    assert listed.json()["body"]["@type"] == "ZTE.CounterDisagreement"
    missing = client.get("/queries/CounterDisagreement", params={"id": "set-none"})
    assert missing.status_code == 404
    occ = client.get("/queries/OccupancyWires", params={"id": "set-1"})
    assert occ.status_code == 409
    assert occ.json()["code"] == "counter_disagreement"
    unc = client.get("/queries/UncountableSheets").json()["body"]
    assert unc["@type"] == "ZTE.UncountableSheetList"
    assert unc["sheets"][0]["reason"] == "counter_disagreement"
    assert unc["sheets"][0]["printed_code"] == "U-FIX-1"
    listed_all = client.get("/queries/CounterDisagreement")
    assert listed_all.status_code == 200
    assert listed_all.json()["body"]["uncountable"][0]["reason"] == "counter_disagreement"


def test_counter_disagreement_query_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    third = _cmd(client, "RecordCounterReport", _report("rust", flip=True))
    assert third.status_code == 409
    listed = client.get("/queries/CounterDisagreement", params={"id": "set-1"})
    assert listed.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.CounterDisagreement" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob


def test_disagreement_publishes_detection_not_wires() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(bulletin=bb))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    third = _cmd(client, "RecordCounterReport", _report("rust", flip=True))
    assert third.status_code == 409
    agr = bb.latest("ZTE.CounterAgreement")
    assert agr is not None
    assert agr["status"] == "disagreed"
    dis = bb.latest("ZTE.CounterDisagreement")
    assert dis is not None
    assert dis["@type"] == "ZTE.CounterDisagreement"
    assert bb.latest("ZTE.OccupancyWires") is None


def test_nist_hash_mismatch_is_detected() -> None:
    client = TestClient(_create_app()())
    _cmd(client, "RecordCounterReport", _report("cpp", hashes=True))
    _cmd(client, "RecordCounterReport", _report("go", hashes=True))
    third = _cmd(client, "RecordCounterReport", _report("rust", hashes=True, flip=True))
    assert third.status_code == 409
    assert third.json()["body"]["@type"] == "ZTE.CounterDisagreement"


def test_incomplete_triple_and_idempotent_retry() -> None:
    client = TestClient(_create_app()())
    first = _cmd(client, "RecordCounterReport", _report("cpp"))
    retry = _cmd(client, "RecordCounterReport", _report("cpp"))
    assert first.status_code == 200
    assert retry.status_code == 200
    clash = _cmd(client, "RecordCounterReport", _report("cpp", flip=True))
    assert clash.status_code == 409
    assert clash.json()["code"] == "duplicate_counter"
    q = client.get("/queries/CounterAgreement", params={"id": "set-1"})
    assert q.status_code == 409
    assert q.json()["code"] == "incomplete_triple"


def test_trigger_mulligan_command_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    _cmd(client, "RecordCounterReport", _report("rust"))
    race = _cmd(
        client,
        "TriggerMulligan",
        {"reason": "counters disagreed in another set", "image_set_id": "set-1"},
    )
    assert race.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "command.TriggerMulligan" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob


def test_mulligan_query_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    _cmd(client, "RecordCounterReport", _report("rust"))
    _cmd(
        client,
        "TriggerMulligan",
        {"reason": "counters disagreed in another set", "image_set_id": "set-1"},
    )
    r = client.get("/queries/Mulligan", params={"id": "set-1"})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.Mulligan" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob


def test_mulligan_records_decision_does_not_void() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(bulletin=bb))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    _cmd(client, "RecordCounterReport", _report("rust"))
    race = _cmd(
        client,
        "TriggerMulligan",
        {"reason": "counters disagreed in another set", "image_set_id": "set-1"},
    )
    assert race.status_code == 200
    assert race.json()["body"]["@type"] == "ZTE.Mulligan"
    listed = bb.latest("ZTE.Mulligan")
    assert listed is not None
    assert listed["reason"] == "counters disagreed in another set"
    q = client.get("/queries/Mulligan", params={"id": "set-1"})
    assert q.status_code == 200
    assert q.json()["body"]["@type"] == "ZTE.Mulligan"
    assert q.json()["body"]["image_set_id"] == "set-1"
    q = client.get("/queries/CounterAgreement", params={"id": "set-1"})
    assert q.json()["body"]["status"] == "agreed"
    missing = _cmd(client, "TriggerMulligan", {})
    assert missing.status_code == 400


def test_mulligan_official_alert_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryNotificationDriver()
    client = TestClient(
        _create_app()(observability=obs, notification_driver=inner)
    )
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    _cmd(client, "RecordCounterReport", _report("rust"))
    race = _cmd(
        client,
        "TriggerMulligan",
        {"reason": "counters disagreed in another set", "image_set_id": "set-1"},
    )
    assert race.status_code == 200
    assert inner.sent[-1]["payload"]["kind"] == "mulligan"
    assert "set-1" not in str(inner.sent[-1]["payload"])
    names = [c["name"] for c in obs.counts]
    assert "send.NotificationDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_counter_disagreement_official_alert_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryNotificationDriver()
    client = TestClient(
        _create_app()(observability=obs, notification_driver=inner)
    )
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    third = _cmd(client, "RecordCounterReport", _report("rust", flip=True))
    assert third.status_code == 409
    assert inner.sent[-1]["payload"]["kind"] == "disagreement"
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "U-FIX-1" not in blob


def test_official_alert_failure_does_not_unwind_mulligan() -> None:
    class _Boom:
        def send(self, channel: str, payload: dict) -> dict:
            raise RuntimeError("push down")

    client = TestClient(_create_app()(notification_driver=_Boom()))
    _cmd(client, "RecordCounterReport", _report("cpp"))
    _cmd(client, "RecordCounterReport", _report("go"))
    _cmd(client, "RecordCounterReport", _report("rust"))
    race = _cmd(client, "TriggerMulligan", {"reason": "observer said so"})
    assert race.status_code == 200
    assert race.json()["body"]["@type"] == "ZTE.Mulligan"


def test_record_virtual_shuffle_command_meter_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    items = ["U-1", "U-2", "U-3", "U-4", "U-5"]
    r = _cmd(
        client,
        "RecordVirtualShuffle",
        {
            "seed": "set-1:cpp",
            "counter_id": "cpp",
            "image_set_id": "set-1",
            "items": items,
        },
    )
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "command.RecordVirtualShuffle" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "set-1:cpp" not in blob
    assert "U-1" not in blob


def test_virtual_shuffle_query_meter_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    items = ["U-1", "U-2", "U-3", "U-4", "U-5"]
    body = {
        "seed": "set-1:cpp",
        "counter_id": "cpp",
        "image_set_id": "set-1",
        "items": items,
    }
    _cmd(client, "RecordVirtualShuffle", body)
    r = client.get("/queries/VirtualShuffle", params={"id": "set-1:cpp"})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.VirtualShuffle" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-1" not in blob
    assert "set-1:cpp" not in blob
    assert "U-1" not in blob


def test_virtual_shuffle_http_is_attested_and_idempotent() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(bulletin=bb))
    items = ["U-1", "U-2", "U-3", "U-4", "U-5"]
    body = {
        "seed": "set-1:cpp",
        "counter_id": "cpp",
        "image_set_id": "set-1",
        "items": items,
    }
    first = _cmd(client, "RecordVirtualShuffle", body)
    assert first.status_code == 200, first.text
    rec = first.json()["body"]
    assert rec["@type"] == "ZTE.VirtualShuffle"
    assert rec["counter_id"] == "cpp"
    assert rec["seed"] == "set-1:cpp"
    assert sorted(rec["order"]) == sorted(items)
    assert rec["order"] != items
    listed = bb.latest("ZTE.VirtualShuffle")
    assert listed is not None
    assert listed["order_sha256"] == rec["order_sha256"]
    q = client.get("/queries/VirtualShuffle", params={"id": "set-1:cpp"})
    assert q.status_code == 200
    assert q.json()["body"]["order_sha256"] == rec["order_sha256"]
    retry = _cmd(client, "RecordVirtualShuffle", body)
    assert retry.status_code == 200
    assert retry.json()["body"]["order_sha256"] == rec["order_sha256"]
    other = _cmd(
        client,
        "RecordVirtualShuffle",
        {
            "seed": "set-1:go",
            "counter_id": "go",
            "image_set_id": "set-1",
            "items": items,
        },
    )
    assert other.status_code == 200
    assert other.json()["body"]["order"] != rec["order"]
    cpp_row = bb.get(
        bulletin_doc_id(
            {"@type": "ZTE.VirtualShuffle", "image_set_id": "set-1", "counter_id": "cpp"}
        )
    )
    go_row = bb.get(
        bulletin_doc_id(
            {"@type": "ZTE.VirtualShuffle", "image_set_id": "set-1", "counter_id": "go"}
        )
    )
    assert cpp_row is not None and cpp_row["order_sha256"] == rec["order_sha256"]
    assert go_row is not None and go_row["order_sha256"] == other.json()["body"]["order_sha256"]
    clash = _cmd(
        client,
        "RecordVirtualShuffle",
        {
            "seed": "set-1:cpp-other",
            "counter_id": "cpp",
            "image_set_id": "set-1",
            "items": items,
        },
    )
    assert clash.status_code == 409
    assert clash.json()["code"] == "duplicate_shuffle"
