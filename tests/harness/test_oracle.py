"""OracleDriver meters omit voter ids. Reveal waits on image commitment."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from http_helpers import cmd
from observability import MemoryObservabilityDriver
from oracle import (
    MemoryOracleDriver,
    NullOracleDriver,
    ObservedOracleDriver,
    observe_oracle,
)


def _wire(ballot_id: str = "U-secret") -> dict:
    return {
        "@type": "ZTE.WireBallot",
        "id": "wire-secret",
        "ballot_id": ballot_id,
        "marks": [{"option_id": "oval-1", "state": "mark"}],
    }


def test_null_eligibility_denies() -> None:
    drv = NullOracleDriver()
    assert drv.eligibility("voter-secret")["eligible"] is False
    assert drv.alive("voter-secret") is False


def test_memory_eligibility_omits_ballot_fields() -> None:
    drv = MemoryOracleDriver()
    drv.put_eligibility("voter-secret", eligible=True, alive=True)
    rec = drv.eligibility("voter-secret")
    assert rec["eligible"] is True
    assert rec["alive"] is True
    assert "family_name" not in rec
    assert "marks" not in rec
    assert drv.alive("voter-secret") is True


def test_reveal_before_commitment_is_early() -> None:
    drv = MemoryOracleDriver()
    rec = drv.commit_test_ballot(_wire())
    try:
        drv.reveal_test_ballot(rec["id"])
        raise AssertionError("expected early reveal")
    except ValueError as e:
        assert "early" in str(e)


def test_reveal_after_commitment_returns_wire() -> None:
    drv = MemoryOracleDriver()
    rec = drv.commit_test_ballot(_wire())
    drv.note_image_commitment(rec["id"])
    opened = drv.reveal_test_ballot(rec["id"])
    assert opened["@type"] == "ZTE.TestBallotReveal"
    assert opened["wire"]["ballot_id"] == "U-secret"


def test_observed_oracle_meters_omit_ids() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryOracleDriver()
    inner.put_eligibility("voter-secret", eligible=True, alive=True)
    drv = observe_oracle(inner, obs)
    drv.eligibility("voter-secret")
    drv.alive("voter-secret")
    rec = drv.commit_test_ballot(_wire("U-secret"))
    drv.note_image_commitment(rec["id"])
    drv.reveal_test_ballot(rec["id"])
    assert observe_oracle(drv, obs) is drv
    assert isinstance(drv, ObservedOracleDriver)
    names = [c["name"] for c in obs.counts]
    assert names == [
        "eligibility.OracleDriver",
        "alive.OracleDriver",
        "commit_test_ballot.OracleDriver",
        "note_image_commitment.OracleDriver",
        "reveal_test_ballot.OracleDriver",
    ]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "voter-secret" not in blob
    assert rec["id"] not in blob
    assert "U-secret" not in blob
    assert "wire-secret" not in blob
    assert "oval-1" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_early_reveal_error_omits_commit_id() -> None:
    obs = MemoryObservabilityDriver()
    drv = observe_oracle(MemoryOracleDriver(), obs)
    rec = drv.commit_test_ballot(_wire())
    try:
        drv.reveal_test_ballot(rec["id"])
        raise AssertionError("expected early reveal")
    except ValueError:
        pass
    names = [c["name"] for c in obs.counts]
    assert "reveal_test_ballot.OracleDriver" in names
    assert "reveal_test_ballot.OracleDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert rec["id"] not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_registration_health_names_null_oracle() -> None:
    h = TestClient(create_app(":memory:")).get("/health").json()
    assert h["oracle"] == "NullOracleDriver"


def test_eligibility_query_omits_voter_id() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryOracleDriver()
    inner.put_eligibility("voter-secret", eligible=True, alive=True)
    client = TestClient(
        create_app(":memory:", oracle_driver=inner, observability=obs)
    )
    denied = client.get("/queries/Eligibility", params={"id": "voter-secret"})
    assert denied.status_code == 401
    r = client.get(
        "/queries/Eligibility",
        params={"id": "voter-secret"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert r.status_code == 200
    body = r.json()["body"]
    assert body["eligible"] is True
    assert "family_name" not in body
    names = [c["name"] for c in obs.counts]
    assert "query.Eligibility" in names
    assert "eligibility.OracleDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "voter-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_aliveness_query_omits_voter_id() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryOracleDriver()
    inner.put_eligibility("voter-secret", eligible=True, alive=True)
    client = TestClient(
        create_app(":memory:", oracle_driver=inner, observability=obs)
    )
    denied = client.get("/queries/Aliveness", params={"id": "voter-secret"})
    assert denied.status_code == 401
    missing = client.get(
        "/queries/Aliveness",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert missing.status_code == 400
    r = client.get(
        "/queries/Aliveness",
        params={"id": "voter-secret"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert r.status_code == 200
    body = r.json()["body"]
    assert body["alive"] is True
    assert "family_name" not in body
    assert "marks" not in body
    unknown = client.get(
        "/queries/Aliveness",
        params={"id": "no-such"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert unknown.json()["body"]["alive"] is False
    names = [c["name"] for c in obs.counts]
    assert "query.Aliveness" in names
    assert "alive.OracleDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "voter-secret" not in blob
    assert "no-such" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_commit_reveal_http_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryOracleDriver()
    client = TestClient(
        create_app(":memory:", oracle_driver=inner, observability=obs)
    )
    denied = cmd(client, "CommitTestBallot", "nobody", _wire())
    assert denied.status_code == 401
    committed = cmd(client, "CommitTestBallot", "gov", _wire("U-secret"))
    assert committed.status_code == 200, committed.text
    cid = committed.json()["commit_id"]
    early = cmd(client, "RevealTestBallot", "gov", {"commit_id": cid})
    assert early.status_code == 409
    assert early.json()["code"] == "early_reveal"
    note = cmd(client, "NoteImageCommitment", "gov", {"printed_code": "U-secret"})
    assert note.status_code == 200
    opened = cmd(client, "RevealTestBallot", "gov", {"commit_id": cid})
    assert opened.status_code == 200, opened.text
    assert opened.json()["@type"] == "ZTE.TestBallotReveal"
    assert opened.json()["wire"]["ballot_id"] == "U-secret"
    names = [c["name"] for c in obs.counts]
    assert "command.CommitTestBallot" in names
    assert "command.RevealTestBallot" in names
    assert "commit_test_ballot.OracleDriver" in names
    assert "note_printed.OracleDriver" in names
    assert "reveal_test_ballot.OracleDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert cid not in blob
    assert "U-secret" not in blob
    assert "wire-secret" not in blob
    assert "oval-1" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_note_printed_unlocks_matching_wire() -> None:
    drv = MemoryOracleDriver()
    rec = drv.commit_test_ballot(_wire("U-secret"))
    drv.note_printed("other-U")
    try:
        drv.reveal_test_ballot(rec["id"])
        raise AssertionError("expected early reveal")
    except ValueError as e:
        assert "early" in str(e)
    drv.note_printed("U-secret")
    opened = drv.reveal_test_ballot(rec["id"])
    assert opened["wire"]["ballot_id"] == "U-secret"
