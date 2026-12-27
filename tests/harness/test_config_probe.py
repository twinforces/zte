"""Config probe detects drift and will not promote it without a signed actor."""

from __future__ import annotations

import pytest

from config_probe import (
    ACCEPT,
    REFUSE,
    canonical_facts,
    config_sha256,
    probe_config,
    sign_config_change,
)

STAMP = "2026-12-26T20:38:00Z"
BASE = {
    "sysDescr": "zte-scan-station 1",
    "firmware": "1.0.0",
    "product": "ZTE",
}


def test_drops_keys_outside_the_allowlist() -> None:
    facts = canonical_facts({**BASE, "community": "public", "jobName": "secret"})
    assert "community" not in facts
    assert "jobName" not in facts
    assert facts["firmware"] == "1.0.0"


def test_matched_probe_has_no_disagreement() -> None:
    row = probe_config(BASE, dict(BASE), device_id="station-1", probed_at=STAMP)
    assert row["@type"] == "ZTE.ConfigProbe"
    assert row["status"] == "matched"
    assert row["disagreement"] is None
    assert row["expected_sha256"] == config_sha256(BASE)
    assert row["expected_sha256"] == row["observed_sha256"]


def test_firmware_change_is_disagreement_not_a_new_baseline() -> None:
    observed = {**BASE, "firmware": "1.0.1"}
    row = probe_config(BASE, observed, device_id="station-1", probed_at=STAMP)
    assert row["status"] == "disagreed"
    ev = row["disagreement"]
    assert ev["@type"] == "ZTE.ConfigDisagreement"
    assert ev["changed_keys"] == ["firmware"]
    assert "sign-off" in ev["summary"]
    assert row["expected_sha256"] == config_sha256(BASE)
    assert row["observed_sha256"] == config_sha256(observed)
    assert row["expected"]["firmware"] == "1.0.0"


def test_unsigned_change_cannot_be_signed_without_an_actor() -> None:
    row = probe_config(BASE, {**BASE, "firmware": "9"}, device_id="s", probed_at=STAMP)
    with pytest.raises(ValueError, match="missing_actor"):
        sign_config_change(row, actor_key_id="", decision=ACCEPT, signed_at=STAMP)


def test_refuse_keeps_the_old_expected() -> None:
    row = probe_config(BASE, {**BASE, "firmware": "9"}, device_id="s", probed_at=STAMP)
    out = sign_config_change(
        row, actor_key_id="gov", decision=REFUSE, signed_at=STAMP
    )
    assert out["status"] == "refused"
    assert out["expected"]["firmware"] == "1.0.0"
    assert out["sign_off"]["actor_key_id"] == "gov"
    assert out["sign_off"]["decision"] == "refuse"
    assert out["disagreement"]["changed_keys"] == ["firmware"]


def test_accept_promotes_observed_and_keeps_the_prior_hash() -> None:
    observed = {**BASE, "firmware": "1.0.1"}
    row = probe_config(BASE, observed, device_id="s", probed_at=STAMP)
    prior = row["expected_sha256"]
    out = sign_config_change(
        row, actor_key_id="gov", decision=ACCEPT, signed_at=STAMP
    )
    assert out["status"] == "accepted"
    assert out["expected"]["firmware"] == "1.0.1"
    assert out["expected_sha256"] == config_sha256(observed)
    assert out["sign_off"]["previous_expected_sha256"] == prior
    assert out["disagreement"] is None


def test_matched_probe_does_not_need_sign_off() -> None:
    row = probe_config(BASE, dict(BASE), device_id="s", probed_at=STAMP)
    with pytest.raises(ValueError, match="no_change"):
        sign_config_change(row, actor_key_id="gov", decision=ACCEPT, signed_at=STAMP)


def test_second_sign_off_is_refused() -> None:
    row = probe_config(BASE, {**BASE, "firmware": "9"}, device_id="s", probed_at=STAMP)
    once = sign_config_change(
        row, actor_key_id="gov", decision=REFUSE, signed_at=STAMP
    )
    with pytest.raises(ValueError, match="already_signed"):
        sign_config_change(once, actor_key_id="auditor", decision=ACCEPT, signed_at=STAMP)


def test_probe_requires_device_id() -> None:
    with pytest.raises(ValueError, match="missing_device"):
        probe_config(BASE, BASE, device_id="  ", probed_at=STAMP)


def test_http_sign_off_is_a_command_not_auto_heal(client) -> None:
    from http_helpers import cmd

    expected = cmd(
        client,
        "RecordExpectedConfig",
        "gov",
        {"device_id": "station-1", "facts": BASE},
    )
    assert expected.status_code == 200, expected.text
    observed = cmd(
        client,
        "RecordObservedConfig",
        "gov",
        {"device_id": "station-1", "facts": {**BASE, "firmware": "9"}},
    )
    assert observed.status_code == 200
    assert observed.json()["status"] == "disagreed"
    got = client.get(
        "/queries/ConfigProbe",
        params={"id": "station-1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert got.status_code == 200
    assert got.json()["body"]["status"] == "disagreed"
    unsigned = got.json()["body"]["expected"]["firmware"]
    assert unsigned == "1.0.0"
    signed = cmd(
        client,
        "SignConfigChange",
        "gov",
        {"device_id": "station-1", "decision": "accept"},
    )
    assert signed.status_code == 200, signed.text
    assert signed.json()["status"] == "accepted"
    again = client.get(
        "/queries/ConfigProbe",
        params={"id": "station-1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert again["expected"]["firmware"] == "9"
    assert again["sign_off"]["actor_key_id"] == "gov"
