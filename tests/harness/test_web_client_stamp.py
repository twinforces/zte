"""Command facts stamp the HTTP peer and User-Agent. Queries do not."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd, meta
from ledger import Ledger, sanitize_client_ip, sanitize_user_agent


def test_sanitize_ip_and_user_agent() -> None:
    assert sanitize_client_ip("127.0.0.1") == "127.0.0.1"
    assert sanitize_client_ip("::1") == "::1"
    assert sanitize_client_ip("testclient") == "testclient"
    assert sanitize_client_ip("not a host") is None
    assert sanitize_client_ip("8.8.8.8; DROP") is None
    ua = sanitize_user_agent("Mozilla/5.0\n(Macintosh)\x00ZTE")
    assert ua == "Mozilla/5.0 (Macintosh) ZTE"
    assert "\n" not in ua
    long = "A" * 400
    assert len(sanitize_user_agent(long) or "") == 256


def test_append_fact_drops_smuggled_web_fields() -> None:
    led = Ledger(":memory:")
    led.stamp_actor("gov")
    fid = led.append_fact(
        "ZTE.DefineParty",
        {
            "@type": "ZTE.DefineParty",
            "party_id": "p",
            "client_ip": "8.8.8.8",
            "user_agent": "spoof",
        },
    )
    row = json_body(led, fid)
    assert "client_ip" not in row
    assert "user_agent" not in row
    led.stamp_web("10.0.0.9", "ClerkBrowser/1")
    fid2 = led.append_fact(
        "ZTE.DefineParty",
        {
            "@type": "ZTE.DefineParty",
            "party_id": "q",
            "client_ip": "8.8.8.8",
            "user_agent": "spoof",
        },
    )
    row2 = json_body(led, fid2)
    assert row2["client_ip"] == "10.0.0.9"
    assert row2["user_agent"] == "ClerkBrowser/1"


def json_body(led: Ledger, fid: str) -> dict:
    import json

    raw = led.con.execute(
        "SELECT body_json FROM facts WHERE id = ?", [fid]
    ).fetchone()[0]
    return json.loads(raw)


def test_http_command_stamps_browser_and_ip(client: TestClient) -> None:
    ua = "Mozilla/5.0 (Macintosh; ZTEClerk)"
    r = client.post(
        "/commands/DefineParty",
        json={
            "meta": meta("gov"),
            "body": {
                "abbreviation": "WEB",
                "name": "Web Party",
                "client_ip": "8.8.8.8",
                "user_agent": "spoof",
            },
        },
        headers={"User-Agent": ua, "X-Forwarded-For": "203.0.113.9"},
    )
    assert r.status_code == 200, r.text
    pid = r.json()["party_id"]
    hist = client.get(
        "/queries/RecordHistory",
        params={"id": pid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["lines"]
    party = [ln for ln in hist if ln.get("what") == "ZTE.DefineParty"]
    assert party
    line = party[0]
    assert line["user_agent"] == ua
    assert line["client_ip"] in ("testclient", "127.0.0.1")
    assert line["client_ip"] != "203.0.113.9"
    assert line["client_ip"] != "8.8.8.8"


def test_query_does_not_write_web_stamp(client: TestClient) -> None:
    r = cmd(
        client,
        "DefineParty",
        "gov",
        {"abbreviation": "QRY", "name": "Query Party"},
    )
    assert r.status_code == 200, r.text
    pid = r.json()["party_id"]
    before = client.get(
        "/queries/RecordHistory",
        params={"id": pid},
        headers={"X-ZTE-Actor-Key-Id": "gov", "User-Agent": "Looker/9"},
    ).json()["body"]["lines"]
    after = client.get(
        "/queries/RecordHistory",
        params={"id": pid},
        headers={"X-ZTE-Actor-Key-Id": "gov", "User-Agent": "Looker/9"},
    ).json()["body"]["lines"]
    assert len(after) == len(before)
    assert not any(ln.get("user_agent") == "Looker/9" for ln in after)
