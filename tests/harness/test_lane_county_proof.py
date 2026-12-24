"""Lane County Nov 3 2026 proof ballot parses into a 72-contest catalog."""

from __future__ import annotations

import hashlib

from lane_county_proof import (
    CONTEST_COUNT,
    FILED_CANDIDATES,
    PROOF_PDF,
    PROOF_SHA256,
    PROOF_TEXT,
    contest_by_name,
    named_candidates,
    parse_lane_county_proof,
)
from primary_style import ballot_group


def test_vendored_proof_pdf_hash() -> None:
    assert PROOF_PDF.is_file()
    digest = hashlib.sha256(PROOF_PDF.read_bytes()).hexdigest()
    assert digest == PROOF_SHA256
    assert PROOF_TEXT.is_file()


def test_parse_matches_e019_counts() -> None:
    contests = parse_lane_county_proof()
    assert len(contests) == CONTEST_COUNT
    assert len(named_candidates(contests)) == FILED_CANDIDATES
    measures = [c for c in contests if c["measure_no"]]
    assert {c["measure_no"] for c in measures} == {
        "20-386",
        "20-387",
        "20-388",
        "20-389",
    }
    assert contest_by_name(contests, "Measure 20-386")["kind"] == "initiative"
    assert contest_by_name(contests, "Measure 20-387")["kind"] == "proposition"
    filed_offices = [
        c for c in contests if c["kind"] == "candidate_office" and c["filed"] is not None
    ]
    for c in filed_offices:
        assert c["filed"] == len(c["options"]), c["name"]
    names = [c["name"] for c in contests]
    assert len(names) == len(set(names))
    assert all("Contest Total" not in (c.get("jurisdiction") or "") for c in contests)


def test_federal_and_n_of_m_city_races() -> None:
    contests = parse_lane_county_proof()
    sen = contest_by_name(contests, "US Senator")
    assert sen["vote_for"] == 1
    assert sen.get("primary_party") is None
    assert [o["name"] for o in sen["options"]] == [
        "David Brock Smith",
        "Jeff Merkley",
        "Gary Lyndon Dye",
        "Chris Henry",
    ]
    assert sen["options"][1]["party"] == "Democrat, Working Families"
    parties = {o["party"] for o in sen["options"]}
    assert any("Democrat" in (p or "") for p in parties)
    assert any("Republican" in (p or "") for p in parties)
    dunes = contest_by_name(contests, "City of Dunes City Councilor")
    assert dunes["vote_for"] == 3
    assert len(dunes["options"]) == 4
    veneta = contest_by_name(contests, "City of Veneta Councilor")
    assert veneta["vote_for"] == 2
    oak = contest_by_name(contests, "City of Oakridge Councilor")
    assert oak["vote_for"] == 3
    assert [o["name"] for o in oak["options"]] == [
        "Thaddeus Franklin Carter",
        "Jeffrey Crosby",
        "Goat Crudup",
        "Bee Havior",
        "Dirk (Poncho) Tarman",
        "Kim Fresenburg",
    ]
    florence = contest_by_name(contests, "City of Florence Councilor (Unexpired")
    assert florence["vote_for"] == 2
    assert [o["name"] for o in florence["options"]] == [
        "Mike Webb",
        "Elijah Yager",
        "Haylee Cole",
        "Renee Lo Pilato",
    ]
    junc = contest_by_name(contests, "City of Junction City Councilor")
    assert junc["vote_for"] == 4
    westfir = contest_by_name(contests, "City of Westfir Mayor")
    assert westfir["write_in"] is True
    assert westfir["options"] == []
    linn = contest_by_name(contests, "Linn Soil & Water Conservation Director, Zone 1")
    assert linn["options"][0]["name"] == "Hubert Christensen"
    assert ballot_group(sen) == "Federal offices"
    sheriff = contest_by_name(contests, "Sheriff")
    assert ballot_group(sheriff) == "County offices"
    dunes_mayor = contest_by_name(contests, "City of Dunes City Mayor")
    assert ballot_group(dunes_mayor) == "City offices"
    measure = contest_by_name(contests, "Measure 20-386")
    assert ballot_group(measure) == "City offices"
