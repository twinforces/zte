"""Role × command matrix is published data. m/n are not a slogan."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from app import create_app
from command_matrix import MATRIX_PATH, cells, disposition, endorsement_policy, load_matrix
from http_helpers import cmd

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "docs" / "contracts" / "openapi" / "zte-cqrs.yaml"


def test_matrix_covers_every_openapi_command() -> None:
    spec = yaml.safe_load(SPEC.read_text())
    names = spec["paths"]["/commands/{name}"]["post"]["parameters"][0]["schema"]["enum"]
    listed = set(cells())
    assert set(names) == listed


def test_policy_integers_are_ledger_shaped() -> None:
    policy = endorsement_policy()
    assert policy["@type"] == "ZTE.EndorsementPolicy"
    assert policy["m"] == 3
    assert policy["n"] == 5
    assert policy["m"] <= policy["n"]


def test_observer_refuses_roll_and_typesetting() -> None:
    assert disposition("observer", "RegisterVoter") == "refuse"
    assert disposition("observer", "DefineContest") == "refuse"
    assert disposition("observer", "SubmitObserverReport") == "live"


def test_officialdom_shares_the_command_default() -> None:
    for role in (
        "official",
        "clerk",
        "registrar",
        "internal_oracle",
        "oracle",
        "board",
        "endorser",
        "auditor",
    ):
        assert disposition(role, "RegisterVoter") == "pending"
        assert disposition(role, "DefineContest") == "gov"
        assert disposition(role, "EndorsePending") == "live"


def test_outsiders_are_the_edge() -> None:
    assert disposition("party", "RegisterVoter") == "refuse"
    assert disposition("party", "SoftDeleteVoter") == "refuse"
    assert disposition("party", "EndorsePending") == "live"
    assert disposition("party", "DefineContest") == "refuse"
    assert disposition("precinct", "RecordCheckIn") == "live"
    assert disposition("precinct", "RegisterVoter") == "refuse"
    assert disposition("canary", "RecordCanaryClaim") == "live"
    assert disposition("canary", "RegisterVoter") == "refuse"
    assert disposition("stranger", "RegisterVoter") == "refuse"
    assert disposition("external_oracle", "CommitTestBallot") == "live"
    assert disposition("internal_oracle", "CommitTestBallot") == "refuse"
    assert disposition("official", "CommitTestBallot") == "refuse"
    assert disposition("external_oracle", "RegisterVoter") == "refuse"


def test_query_returns_policy_and_cells() -> None:
    client = TestClient(create_app(":memory:"))
    r = client.get("/queries/CommandMatrix", headers={"X-ZTE-Actor-Key-Id": "gov"})
    assert r.status_code == 200, r.text
    body = r.json()["body"]
    assert body["@type"] == "ZTE.CommandMatrix"
    assert body["endorsement_policy"]["m"] == 3
    assert body["endorsement_policy"]["n"] == 5
    assert body["cells"]["RegisterVoter"]["observer"] == "refuse"
    assert body["cells"]["DefineContest"]["official"] == "gov"
    assert body["legend"]["pending"]["emoji"] == "⏳"
    assert body["cells_emoji"]["RegisterVoter"]["official"] == "⏳"
    assert body["cells_emoji"]["DefineContest"]["official"] == "🏛️"
    assert body["cells_emoji"]["RegisterVoter"]["observer"] == "🚫"


def test_observer_role_cannot_register() -> None:
    client = TestClient(create_app(":memory:"))
    enrolled = cmd(
        client,
        "EnrollHardwareKey",
        "gov",
        {"key_id": "obs-1", "seat_id": "civic", "role": "observer"},
    )
    assert enrolled.status_code == 200, enrolled.text
    denied = cmd(
        client,
        "RegisterVoter",
        "obs-1",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "unauthorized_role"


def test_precinct_role_cannot_register() -> None:
    client = TestClient(create_app(":memory:"))
    enrolled = cmd(
        client,
        "EnrollHardwareKey",
        "gov",
        {"key_id": "pct-1", "seat_id": "gov", "role": "precinct"},
    )
    assert enrolled.status_code == 200, enrolled.text
    denied = cmd(
        client,
        "RegisterVoter",
        "pct-1",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "unauthorized_role"


def test_party_role_cannot_register_but_may_endorse() -> None:
    client = TestClient(create_app(":memory:"))
    enrolled = cmd(
        client,
        "EnrollHardwareKey",
        "gov",
        {"key_id": "party-watch", "seat_id": "party-a", "role": "party"},
    )
    assert enrolled.status_code == 200, enrolled.text
    denied = cmd(
        client,
        "RegisterVoter",
        "party-watch",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "unauthorized_role"
    proposed = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    assert proposed.status_code == 200, proposed.text
    signed = cmd(
        client,
        "EndorsePending",
        "party-watch",
        {"proposal_id": proposed.json()["proposal_id"]},
    )
    assert signed.status_code == 200, signed.text
    assert signed.json()["status"] == "pending"


def test_pending_response_carries_policy_mn() -> None:
    client = TestClient(create_app(":memory:"))
    r = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    policy = endorsement_policy()
    assert body["m"] == policy["m"]
    assert body["n"] == policy["n"]
    pending = client.get(
        "/queries/ListPendingProposals", headers={"X-ZTE-Actor-Key-Id": "gov"}
    ).json()["body"]["proposals"]
    assert pending[0]["m"] == policy["m"]
    assert pending[0]["n"] == policy["n"]


def test_matrix_file_is_the_contract() -> None:
    raw = json.loads(MATRIX_PATH.read_text())
    assert raw["@type"] == "ZTE.CommandMatrix"
    assert load_matrix()["endorsement_policy"]["m"] == raw["endorsement_policy"]["m"]
