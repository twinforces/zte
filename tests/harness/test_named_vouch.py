"""Named vouch is a ledger fact. Matrix is the ceiling. Not passkeys."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd
from vouch import check_vouch, command_granted, scope_subset


def test_scope_cannot_widen() -> None:
    assert scope_subset("springfield", "*")
    assert scope_subset("springfield", "springfield,oakridge")
    assert not scope_subset("*", "springfield")
    assert not scope_subset("oakridge", "springfield")


def test_http_vouch_tree_and_command_subset(client: TestClient) -> None:
    front = cmd(
        client,
        "EnrollHardwareKey",
        "gov",
        {
            "key_id": "front-desk",
            "seat_id": "gov",
            "role": "official",
            "email": "desk@lane.example.test",
            "precinct_scope": "springfield",
            "may_commands": ["RegisterVoter", "SoftDeleteVoter"],
        },
    )
    assert front.status_code == 200, front.text
    assert front.json()["vouched_by"] == "gov"
    typeset = cmd(
        client,
        "DefineContest",
        "front-desk",
        {"name": "Mayor", "kind": "candidate_office", "vote_for": 1},
    )
    assert typeset.status_code == 403
    assert typeset.json()["code"] == "command_not_granted"
    chair = cmd(
        client,
        "EnrollHardwareKey",
        "gov",
        {
            "key_id": "dem-chair",
            "seat_id": "party-a",
            "role": "party",
            "precinct_scope": "springfield",
            "may_enroll": ["observer", "precinct"],
            "may_commands": ["EnrollHardwareKey", "EndorsePending", "RevokeHardwareKey"],
        },
    )
    assert chair.status_code == 200, chair.text
    official = cmd(
        client,
        "EnrollHardwareKey",
        "dem-chair",
        {"key_id": "sneaky", "role": "official"},
    )
    assert official.status_code == 403
    assert official.json()["code"] == "cannot_enroll"
    widen = cmd(
        client,
        "EnrollHardwareKey",
        "dem-chair",
        {
            "key_id": "wide",
            "role": "observer",
            "precinct_scope": "*",
        },
    )
    assert widen.status_code == 403
    assert widen.json()["code"] == "scope_widen"
    watcher = cmd(
        client,
        "EnrollHardwareKey",
        "dem-chair",
        {
            "key_id": "charlie",
            "seat_id": "party-a",
            "role": "observer",
            "precinct_scope": "springfield",
        },
    )
    assert watcher.status_code == 200, watcher.text
    assert watcher.json()["vouched_by"] == "dem-chair"
    listed = client.get(
        "/queries/ListHardwareKeys", headers={"X-ZTE-Actor-Key-Id": "gov"}
    ).json()["body"]["keys"]
    by_id = {k["key_id"]: k for k in listed}
    assert by_id["charlie"]["vouched_by"] == "dem-chair"
    assert by_id["front-desk"]["may_commands"] == "RegisterVoter,SoftDeleteVoter"
    gone = cmd(
        client,
        "RevokeHardwareKey",
        "gov",
        {"key_id": "dem-chair", "reason": "left the county"},
    )
    assert gone.status_code == 200, gone.text
    still = client.get(
        "/queries/HardwareKey",
        params={"id": "charlie"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert still["valid"] is True
    assert still["vouched_by"] == "dem-chair"
    again = cmd(
        client,
        "EnrollHardwareKey",
        "dem-chair",
        {"key_id": "delta", "role": "observer", "precinct_scope": "springfield"},
    )
    assert again.status_code == 401


def test_check_vouch_names_the_parent() -> None:
    actor = {
        "key_id": "gov",
        "seat_id": "gov",
        "role": "official",
        "precinct_scope": "*",
        "valid": True,
        "vouched_by": None,
        "may_enroll": None,
        "may_commands": None,
    }
    out = check_vouch(actor, {"key_id": "bob", "role": "party", "may_enroll": ["observer"]})
    assert out["vouched_by"] == "gov"
    assert command_granted(actor, "EnrollHardwareKey")
