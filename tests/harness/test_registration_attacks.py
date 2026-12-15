"""Red-team fixtures for registration DETECTED / patched rows.

Why: a toxic office must not silently win. Inject the attack, assert the
public or ledger signal. IRL rows (shirt, sole-office custody) are not tests.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd, commit_register

ACK_FORBIDDEN = (
    "family_name",
    "given_name",
    "marks",
    "ballot_id",
    "checksum_id",
    "E",
    "U",
    "envelope_secret",
)


def test_hard_delete_aliases_are_bugs(client: TestClient) -> None:
    for name in ("HardDelete", "HardDeleteVoter", "PurgeVoter", "EraseVoter"):
        r = cmd(client, name, "gov", {"record_id": "x"})
        assert r.status_code == 400, name
        assert r.json()["code"] == "hard_delete_forbidden"


def test_unknown_actor_cannot_propose(client: TestClient) -> None:
    r = cmd(
        client,
        "RegisterVoter",
        "not-a-seat",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    assert r.status_code == 401
    assert r.json()["code"] == "unknown_actor"


def test_two_of_five_does_not_write_the_roll(client: TestClient) -> None:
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
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    last = client.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    assert last == []
    pub = client.get("/queries/PublicAggregates").json()["body"]
    assert pub["active_count"] == 0


def test_duplicate_seat_endorse_is_not_a_second_signature(client: TestClient) -> None:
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
    pid = r.json()["proposal_id"]
    again = cmd(client, "EndorsePending", "gov", {"proposal_id": pid})
    assert again.status_code == 409
    assert again.json()["code"] == "duplicate_seat"


def test_ack_never_carries_marks_or_names(client: TestClient) -> None:
    vid = commit_register(client, "Ada", "Lovelace")
    body = client.get("/queries/PersonalStatus", params={"id": vid}).json()["body"]
    assert body["@type"] == "ZTE.PersonalViewAck"
    assert body["kind"] == "participation"
    blob = str(body)
    assert "Lovelace" not in blob
    assert "Ada" not in blob
    for key in ACK_FORBIDDEN:
        assert key not in body


def test_soft_delete_ack_is_provisional_not_a_ballot(client: TestClient) -> None:
    vid = commit_register(client, "Ada", "Lovelace")
    r = cmd(client, "SoftDeleteVoter", "gov", {"record_id": vid, "reason": "moved"})
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    cmd(client, "EndorsePending", "civic", {"proposal_id": pid})
    body = client.get("/queries/PersonalStatus", params={"id": vid}).json()["body"]
    assert body["kind"] == "provisional"
    assert "Lovelace" not in str(body)


def test_mass_lastname_cohort_shows_on_public_frequencies(client: TestClient) -> None:
    # Silent mass patterned write is DETECTED by last-name frequencies.
    for i in range(4):
        commit_register(client, f"N{i}", "Smith")
    last = client.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    assert {"lastname": "Smith", "count": 4} in last


def test_mass_soft_delete_cohort_drops_frequency_keeps_history(client: TestClient) -> None:
    ids = [commit_register(client, f"N{i}", "Smith") for i in range(3)]
    for vid in ids:
        r = cmd(client, "SoftDeleteVoter", "gov", {"record_id": vid, "reason": "purge"})
        pid = r.json()["proposal_id"]
        cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
        done = cmd(client, "EndorsePending", "auditor", {"proposal_id": pid})
        assert done.json()["status"] == "accepted"
    last = client.get("/queries/LastNameFrequencies").json()["body"]["rows"]
    assert last == []
    off = client.get(
        "/queries/OfficialVoterRecord",
        params={"id": ids[0]},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert off["valid"] is False
    assert off["family_name"] == "Smith"


def test_cutoff_blocks_mirror_not_official_record(client: TestClient) -> None:
    old = commit_register(client, "Old", "Name")
    cmd(client, "PublishRollCutoff", "gov", {"cutoff_at": "2026-12-15T21:00:00Z"})
    new = commit_register(client, "New", "Name")
    mirror_ids = {
        v["id"]
        for v in client.get("/queries/PrecinctMirror", params={"precinct_id": "p1"}).json()[
            "body"
        ]["voters"]
    }
    assert old in mirror_ids
    assert new not in mirror_ids
    assert (
        client.get(
            "/queries/OfficialVoterRecord",
            params={"id": new},
            headers={"X-ZTE-Actor-Key-Id": "gov"},
        ).status_code
        == 200
    )


def test_official_query_without_piv_shaped_header_is_401(client: TestClient) -> None:
    vid = commit_register(client, "Ada", "Lovelace")
    r = client.get("/queries/OfficialVoterRecord", params={"id": vid})
    assert r.status_code == 401


def test_personal_status_missing_id_is_400(client: TestClient) -> None:
    r = client.get("/queries/PersonalStatus")
    assert r.status_code == 400
