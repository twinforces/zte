"""Parallel Address rows: unrounded points, colocator grid, master_id uses."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import cmd, commit_register


def _register_at(client: TestClient, given: str, family: str, lat: float, lon: float) -> str:
    r = cmd(
        client,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": given,
            "family_name": family,
            "precinct_id": "p1",
            "geocode_status": "ok",
            "Voter": {
                "@type": "VRI.Voter",
                "Name": {"@type": "VRI.Name", "FirstName": given, "LastName": family},
                "ResidenceAddress": {
                    "@type": "addr.NumberedThoroughfareAddress_type",
                    "CompleteAddressNumber": "10",
                    "CompleteStreetName": "E 8th Ave",
                    "CompletePlaceName1": "Eugene",
                    "StateName": "OR",
                    "ZipCode": "97401",
                    "AddressLatitude": lat,
                    "AddressLongitude": lon,
                },
            },
        },
    )
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    done = cmd(client, "EndorsePending", "party-b", {"proposal_id": pid})
    return done.json()["voter_id"]


def test_address_uses_share_master_and_keep_unrounded(client: TestClient) -> None:
    ada = _register_at(client, "Ada", "Lovelace", 44.04962, -123.10503)
    charles = _register_at(client, "Charles", "Babbage", 44.049619, -123.105029)
    off = client.get(
        "/queries/OfficialVoterRecord",
        params={"id": ada},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert off["LatLng"]["Latitude"] == 44.04962
    assert off["colocator"] == "LL:44.0496:-123.1050"
    uses = client.get(
        "/queries/AddressUses",
        params={"id": ada},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]
    assert uses["@type"] == "ZTE.AddressUses"
    row = uses["items"][0]
    assert row["latitude"] == 44.04962
    assert row["address_type"] == "residence"
    assert row["owner_id"] == ada
    assert row["canonical_address"]
    grid = client.get(
        "/queries/AddressUses",
        params={"id": "LL:44.0496:-123.1050"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["items"]
    owners = {u["owner_id"] for u in grid}
    assert owners == {ada, charles}
    masters = {u["master_id"] for u in grid}
    assert len(masters) == 1
    leak = client.get("/queries/AddressUses", params={"id": ada})
    assert leak.status_code == 401


def test_commit_register_without_street_still_works(client: TestClient) -> None:
    vid = commit_register(client, "Hedy", "Lamarr")
    uses = client.get(
        "/queries/AddressUses",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["items"]
    assert uses == []
