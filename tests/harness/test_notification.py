"""NotificationDriver sends ACKs. Voter ids and ballot bits are not series."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from http_helpers import cmd, commit_register
from observability import MemoryObservabilityDriver
from notify import (
    MemoryNotificationDriver,
    NullNotificationDriver,
    ObservedNotificationDriver,
    observe_notify,
)


def _ack(**extra: str) -> dict:
    body = {
        "@type": "ZTE.PersonalViewAck",
        "kind": "participation",
        "at": "2026-12-16T20:00:00Z",
        "note": "registered",
    }
    body.update(extra)
    return body


def test_null_send_swallows() -> None:
    out = NullNotificationDriver().send("chan-secret", _ack())
    assert out["kind"] == "participation"


def test_memory_records_ack_not_ballot() -> None:
    drv = MemoryNotificationDriver()
    out = drv.send("chan-secret", _ack())
    assert out["@type"] == "ZTE.PersonalViewAck"
    assert drv.sent[0]["channel"] == "chan-secret"
    assert "marks" not in drv.sent[0]["payload"]


def test_official_alert_kinds() -> None:
    drv = MemoryNotificationDriver()
    drv.send(
        "official-secret",
        {"@type": "ZTE.OfficialAlert", "kind": "disagreement", "at": "t"},
    )
    drv.send(
        "official-secret",
        {"@type": "ZTE.OfficialAlert", "kind": "mulligan", "at": "t"},
    )
    kinds = [s["payload"]["kind"] for s in drv.sent]
    assert kinds == ["disagreement", "mulligan"]


def test_forbidden_marks_rejected() -> None:
    drv = MemoryNotificationDriver()
    try:
        drv.send("chan-secret", _ack(marks="oval-1"))
        raise AssertionError("expected forbidden field")
    except ValueError as e:
        assert "forbidden" in str(e)


def test_png_bytes_rejected() -> None:
    drv = MemoryNotificationDriver()
    try:
        drv.send(
            "chan-secret",
            {
                "@type": "ZTE.PersonalViewAck",
                "kind": "participation",
                "note": b"\x89PNG",
            },
        )
        raise AssertionError("expected binary forbidden")
    except ValueError as e:
        assert "binary" in str(e)


def test_observed_send_meters_omit_channel() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryNotificationDriver()
    drv = observe_notify(inner, obs)
    rec = drv.send("voter-secret", _ack())
    drv.send(
        "official-secret",
        {"@type": "ZTE.OfficialAlert", "kind": "mulligan", "at": "t"},
    )
    assert observe_notify(drv, obs) is drv
    assert isinstance(drv, ObservedNotificationDriver)
    names = [c["name"] for c in obs.counts]
    assert names == ["send.NotificationDriver", "send.NotificationDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "voter-secret" not in blob
    assert "official-secret" not in blob
    assert rec["kind"] not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_send_error_omits_channel() -> None:
    class _Boom:
        def send(self, channel: str, payload: dict) -> dict:
            raise RuntimeError("push down")

    obs = MemoryObservabilityDriver()
    drv = observe_notify(_Boom(), obs)
    try:
        drv.send("voter-secret", _ack())
        raise AssertionError("expected boom")
    except RuntimeError:
        pass
    names = [c["name"] for c in obs.counts]
    assert "send.NotificationDriver" in names
    assert "send.NotificationDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "voter-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_registration_health_names_null_notification() -> None:
    h = TestClient(create_app(":memory:")).get("/health").json()
    assert h["notification"] == "NullNotificationDriver"


def test_register_sends_participation_ack_omitting_ids() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryNotificationDriver()
    client = TestClient(
        create_app(":memory:", notification_driver=inner, observability=obs)
    )
    vid = commit_register(client, "Ada", "Lovelace")
    assert inner.sent
    ack = inner.sent[-1]
    assert ack["channel"] == vid
    assert ack["payload"]["kind"] == "participation"
    assert "Lovelace" not in str(ack["payload"])
    names = [c["name"] for c in obs.counts]
    assert "send.NotificationDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert vid not in blob
    assert "Lovelace" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_soft_delete_sends_provisional_ack() -> None:
    inner = MemoryNotificationDriver()
    client = TestClient(create_app(":memory:", notification_driver=inner))
    vid = commit_register(client, "Ada", "Lovelace")
    r = cmd(client, "SoftDeleteVoter", "gov", {"record_id": vid, "reason": "moved"})
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    done = cmd(client, "EndorsePending", "civic", {"proposal_id": pid})
    assert done.json()["status"] == "accepted"
    kinds = [s["payload"]["kind"] for s in inner.sent]
    assert kinds[-1] == "provisional"
    assert inner.sent[-1]["channel"] == vid


def test_notify_failure_does_not_unwind_register() -> None:
    class _Boom:
        def send(self, channel: str, payload: dict) -> dict:
            raise RuntimeError("push down")

    client = TestClient(create_app(":memory:", notification_driver=_Boom()))
    vid = commit_register(client, "Ada", "Lovelace")
    me = client.get("/queries/PersonalStatus", params={"id": vid}).json()["body"]
    assert me["kind"] == "participation"
