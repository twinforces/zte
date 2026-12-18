"""Felon middle names and PO-box residences are the first two demo oracles."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from comic_voters import comic_person, vri_name
from demo_oracles import ComicFelonOracle, ConjunctionOracle, PoBoxResidenceOracle
from http_helpers import cmd
from irs990_addresses import colocator_kind, load_lane_addresses, residence_address


def test_lane_address_fixture_has_ll_and_po() -> None:
    rows = load_lane_addresses()
    kinds = {r["colocator_kind"] for r in rows}
    assert "ll" in kinds
    assert "po" in kinds
    assert "bogus" not in kinds
    po = next(r for r in rows if r["colocator_kind"] == "po")
    assert colocator_kind(po["colocator"]) == "po"
    assert po["street_name"].upper().startswith("PO")


def test_felon_oracle_uses_villain_middle_name() -> None:
    drv = ComicFelonOracle()
    doom = comic_person("Doctor Doom")
    assert doom is not None
    rec = {"Voter": {"Name": vri_name(doom)}}
    out = drv.eligibility("vid", record=rec)
    assert out["eligible"] is False
    assert out["VoterClassification"][0]["Type"] == "felon"
    assert "Doom" not in str(out)
    hero = {"Voter": {"Name": vri_name(comic_person("Iron Man"))}}
    assert drv.eligibility("vid", record=hero)["eligible"] is True


def test_po_box_oracle_rejects_po_colocator() -> None:
    drv = PoBoxResidenceOracle()
    po = {"colocator": "PO:1589:97439"}
    out = drv.eligibility("vid", record=po)
    assert out["eligible"] is False
    assert out["OtherReason"] == "po-box-residence"
    ll = {"colocator": "LL:43.938:-124.105"}
    assert drv.eligibility("vid", record=ll)["eligible"] is True


def test_conjunction_denies_if_either_oracle_fires() -> None:
    drv = ConjunctionOracle([ComicFelonOracle(), PoBoxResidenceOracle()])
    hero = comic_person("Iron Man")
    assert hero is not None
    both = {
        "Voter": {"Name": vri_name(hero)},
        "colocator": "PO:1:97401",
    }
    assert drv.eligibility("x", record=both)["eligible"] is False
    good = {
        "Voter": {"Name": vri_name(hero)},
        "colocator": "LL:44.0:-123.0",
    }
    assert drv.eligibility("x", record=good)["eligible"] is True


def _register(client: TestClient, person: dict, addr: dict) -> str:
    body = {
        "@type": "ZTE.RegisterVoter",
        "given_name": person["given_name"],
        "family_name": person["family_name"],
        "precinct_id": addr["precinct_id"],
        "colocator": addr["colocator"],
        "address_type": addr["address_type"],
        "Voter": {
            "@type": "VRI.Voter",
            "Name": vri_name(person),
            "ResidenceAddress": residence_address(addr),
        },
    }
    r = cmd(client, "RegisterVoter", "gov", body)
    assert r.status_code == 200, r.text
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    done = cmd(client, "EndorsePending", "party-b", {"proposal_id": pid})
    assert done.json()["status"] == "accepted", done.text
    return done.json()["voter_id"]


def test_eligibility_http_felon_and_po_box() -> None:
    from demo_oracles import demo_oracles

    client = TestClient(create_app(":memory:", oracle_driver=demo_oracles()))
    rows = load_lane_addresses()
    ll = next(r for r in rows if r["colocator_kind"] == "ll")
    po = next(r for r in rows if r["colocator_kind"] == "po")
    doom = comic_person("Doctor Doom")
    iron = comic_person("Iron Man")
    assert doom and iron
    felon_id = _register(client, doom, ll)
    pobox_id = _register(client, iron, po)
    ok_id = _register(client, iron, ll)
    headers = {"X-ZTE-Actor-Key-Id": "gov"}
    felon = client.get("/queries/Eligibility", params={"id": felon_id}, headers=headers)
    pobox = client.get("/queries/Eligibility", params={"id": pobox_id}, headers=headers)
    ok = client.get("/queries/Eligibility", params={"id": ok_id}, headers=headers)
    assert felon.json()["body"]["eligible"] is False
    assert felon.json()["body"]["VoterClassification"][0]["Type"] == "felon"
    assert "Doom" not in felon.text
    assert pobox.json()["body"]["eligible"] is False
    assert pobox.json()["body"]["OtherReason"] == "po-box-residence"
    assert ok.json()["body"]["eligible"] is True
