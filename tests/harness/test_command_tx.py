"""Every Command is one DuckDB transaction. Nested Submit still commits once."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd
from ledger import Ledger


def test_nested_tx_rolls_back_inner_writes() -> None:
    ledger = Ledger()
    ledger.begin_tx()
    ledger.append_fact("ZTE.A", {"@type": "ZTE.A"})
    ledger.begin_tx()
    ledger.append_fact("ZTE.B", {"@type": "ZTE.B"})
    ledger.rollback_tx()
    n = ledger.con.execute("SELECT count(*) FROM facts").fetchone()[0]
    assert n == 0


def test_nested_tx_commits_only_at_outer() -> None:
    ledger = Ledger()
    ledger.begin_tx()
    ledger.append_fact("ZTE.A", {"@type": "ZTE.A"})
    ledger.begin_tx()
    ledger.append_fact("ZTE.B", {"@type": "ZTE.B"})
    ledger.commit_tx()
    n = ledger.con.execute("SELECT count(*) FROM facts").fetchone()[0]
    assert n == 2
    ledger.rollback_tx()
    n = ledger.con.execute("SELECT count(*) FROM facts").fetchone()[0]
    assert n == 0


def test_failed_command_does_not_keep_sibling_writes(client: TestClient) -> None:
    r = cmd(
        client,
        "SubmitElectionDefinition",
        "gov",
        {
            "items": [
                {
                    "command": "DefineParty",
                    "body": {"abbreviation": "DEM", "name": "Democratic Party"},
                },
                {
                    "command": "DefineOption",
                    "body": {
                        "contest_id": "nope",
                        "name": "Ada",
                        "sequence": ["🦊", "💀"],
                    },
                },
            ]
        },
    )
    assert r.status_code == 400
    parties = client.get(
        "/queries/ListParties", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert parties.json()["body"]["parties"] == []
