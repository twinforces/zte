"""CM-8 / VVSG 14.3-C report from typed walks. Missing firmware is Don't Know."""

from __future__ import annotations

from fastapi.testclient import TestClient

from config_probe import canonical_facts
from hardware_inventory import hardware_inventory, item_from_probe
from http_helpers import cmd
from config_probe import probe_config

STAMP = "2026-12-27T16:00:00Z"


def test_allowlist_keeps_bom_and_hashes_drops_community() -> None:
    facts = canonical_facts(
        {
            "product": "EPSON ET-2750 Series",
            "manufacturer": "Epson",
            "model": "ET-2750",
            "serial": "X4DQ065597",
            "png_sha256": "ab" * 32,
            "community": "public",
            "prtMarkerLifeCount": "9001",
        }
    )
    assert facts["serial"] == "X4DQ065597"
    assert "community" not in facts
    assert "prtMarkerLifeCount" not in facts
    assert "firmware" not in facts


def test_report_row_null_firmware_is_dont_know() -> None:
    row = probe_config(
        {},
        {
            "product": "EPSON ET-2750 Series",
            "manufacturer": "Epson",
            "serial": "X4DQ065597",
            "platform": "eSCL",
        },
        device_id="epson-47",
        probed_at=STAMP,
    )
    item = item_from_probe(row)
    assert item["@type"] == "ZTE.HardwareComponent"
    assert item["component_name"] == "EPSON ET-2750 Series"
    assert item["firmware"] is None
    assert item["dont_know_firmware"] is True
    assert item["status"] == "disagreed"
    report = hardware_inventory({"epson-47": row})
    assert report["@type"] == "ZTE.HardwareInventory"
    assert report["item_count"] == 1
    assert "VVSG 2.0 14.3-C" in report["standard"]
    assert "CM-8" in report["standard"]


def test_http_walk_and_public_report(client: TestClient) -> None:
    empty = client.get("/queries/HardwareInventory").json()["body"]
    assert empty["item_count"] == 0
    walked = cmd(
        client,
        "RecordObservedConfig",
        "gov",
        {
            "device_id": "epson-47",
            "facts": {
                "product": "EPSON ET-2750 Series",
                "manufacturer": "Epson",
                "model": "ET-2750",
                "platform": "eSCL",
                "serial": "X4DQ065597",
                "location": "kitchen",
                "sysDescr": "EPSON Built-in 11b/g/n Print Server",
                "png_sha256": "aa" * 32,
            },
        },
    )
    assert walked.status_code == 200, walked.text
    assert walked.json()["status"] == "disagreed"
    pub = client.get("/queries/HardwareInventory").json()["body"]
    # Public: no actor header. Empty firmware is Don't Know, not a failed gather.
    assert pub["@type"] == "ZTE.HardwareInventory"
    assert pub["item_count"] == 1
    row = pub["items"][0]
    assert row["serial"] == "X4DQ065597"
    assert row["firmware"] is None
    assert row["dont_know_firmware"] is True
    assert row["png_sha256"] == "aa" * 32
    signed = cmd(
        client,
        "SignConfigChange",
        "gov",
        {"device_id": "epson-47", "decision": "accept"},
    )
    assert signed.status_code == 200, signed.text
    again = client.get("/queries/HardwareInventory").json()["body"]["items"][0]
    assert again["status"] == "accepted"
    assert again["sign_off"]["actor_key_id"] == "gov"
