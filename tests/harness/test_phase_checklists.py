"""Phase checklists are product JSON plus overlay data. A tick is not proof."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from checklists import (
    ChecklistError,
    load_overlay,
    load_template,
    merge_overlay,
    resolve_item,
)
from http_helpers import cmd

PHASES = {
    "pre_election",
    "logic_and_accuracy",
    "poll_worker",
    "election_night",
    "retain_remove",
}


def test_template_has_five_phases_and_no_contest_totals() -> None:
    tmpl = load_template()
    ids = [p["id"] for p in tmpl["phases"]]
    assert ids == [
        "pre_election",
        "logic_and_accuracy",
        "poll_worker",
        "election_night",
        "retain_remove",
    ]
    blob = " ".join(i["text"] for p in tmpl["phases"] for i in p["items"]).lower()
    assert "contest total" in blob
    assert "not a results tape" in blob


def test_nh_overlay_adds_without_forking_phases() -> None:
    ov = load_overlay("nh")
    merged = merge_overlay(load_template(), ov)
    assert merged["overlay_id"] == "nh"
    assert {p["id"] for p in merged["phases"]} == PHASES
    la = next(p for p in merged["phases"] if p["id"] == "logic_and_accuracy")
    ids = [i["id"] for i in la["items"]]
    assert "la-zero" in ids
    assert "nh-moderator-hashes" in ids
    nh = next(i for i in la["items"] if i["id"] == "nh-moderator-hashes")
    assert nh["source"] == "nh"
    pw = next(p for p in merged["phases"] if p["id"] == "poll_worker")
    opened = next(i for i in pw["items"] if i["id"] == "pw-open")
    assert opened["source"] == "nh"
    assert "Moderator opens" in opened["text"]


def test_hidden_item_cannot_be_resolved() -> None:
    tmpl = load_template()
    ov = {
        "overlay_id": "hide-demo",
        "label": "Hide",
        "phases": {"pre_election": {"hide": ["pe-stock-count"]}},
    }
    merged = merge_overlay(tmpl, ov)
    with pytest.raises(ChecklistError, match="hidden"):
        resolve_item(merged, "pre_election", "pe-stock-count")
    resolve_item(merged, "pre_election", "pe-seals")


def test_unknown_overlay_is_data_not_a_path() -> None:
    with pytest.raises(ChecklistError):
        load_overlay("../secret")
    with pytest.raises(ChecklistError, match="unknown overlay"):
        load_overlay("no-such-county")


def test_http_tick_is_public_and_not_proof(client: TestClient) -> None:
    empty = client.get("/queries/PhaseChecklists").json()["body"]
    assert empty["@type"] == "ZTE.PhaseChecklists"
    assert empty["overlay_id"] == "product"
    assert empty["remaining_count"] == empty["item_count"]
    assert "not proof" in empty["note"].lower()
    ticked = cmd(
        client,
        "CheckPhaseItem",
        "gov",
        {
            "phase_id": "logic_and_accuracy",
            "item_id": "la-zero",
            "precinct_id": "p1",
            "checked": True,
        },
        why="zero deck hashed",
    )
    assert ticked.status_code == 200, ticked.text
    assert ticked.json()["checked"] is True
    pub = client.get(
        "/queries/PhaseChecklists",
        params={"overlay": "product", "precinct_id": "p1"},
    ).json()["body"]
    la = next(p for p in pub["phases"] if p["id"] == "logic_and_accuracy")
    zero = next(i for i in la["items"] if i["id"] == "la-zero")
    assert zero["checked"] is True
    assert zero["check"]["actor_key_id"] == "gov"
    other = client.get(
        "/queries/PhaseChecklists",
        params={"precinct_id": "p2"},
    ).json()["body"]
    la2 = next(p for p in other["phases"] if p["id"] == "logic_and_accuracy")
    z2 = next(i for i in la2["items"] if i["id"] == "la-zero")
    assert z2["checked"] is False


def test_http_nh_overlay_and_hidden_tick(client: TestClient) -> None:
    nh = client.get("/queries/PhaseChecklists", params={"overlay": "nh"}).json()["body"]
    assert nh["overlay_id"] == "nh"
    ids = [
        i["id"]
        for p in nh["phases"]
        if p["id"] == "logic_and_accuracy"
        for i in p["items"]
    ]
    assert "nh-moderator-hashes" in ids
    bad = cmd(
        client,
        "CheckPhaseItem",
        "gov",
        {"phase_id": "pre_election", "item_id": "no-such", "checked": True},
    )
    assert bad.status_code == 404
    unknown = client.get("/queries/PhaseChecklists", params={"overlay": "nope"})
    assert unknown.status_code == 400


def test_party_cannot_tick_the_list(client: TestClient) -> None:
    chair = cmd(
        client,
        "EnrollHardwareKey",
        "gov",
        {
            "key_id": "dem-chair",
            "seat_id": "party-a",
            "role": "party",
            "email": "dem@example.invalid",
            "precinct_scope": "*",
            "may_commands": ["EndorsePending", "SubmitObserverReport"],
        },
    )
    assert chair.status_code == 200, chair.text
    r = cmd(
        client,
        "CheckPhaseItem",
        "dem-chair",
        {
            "phase_id": "poll_worker",
            "item_id": "pw-open",
            "checked": True,
        },
    )
    assert r.status_code == 403
    assert r.json()["code"] == "unauthorized_role"


def test_uncheck_is_soft(client: TestClient) -> None:
    cmd(
        client,
        "CheckPhaseItem",
        "gov",
        {
            "phase_id": "retain_remove",
            "item_id": "rr-hashes",
            "checked": True,
        },
    )
    off = cmd(
        client,
        "CheckPhaseItem",
        "gov",
        {
            "phase_id": "retain_remove",
            "item_id": "rr-hashes",
            "checked": False,
        },
    )
    assert off.status_code == 200, off.text
    pub = client.get("/queries/PhaseChecklists").json()["body"]
    rr = next(p for p in pub["phases"] if p["id"] == "retain_remove")
    hashes = next(i for i in rr["items"] if i["id"] == "rr-hashes")
    assert hashes["checked"] is False
