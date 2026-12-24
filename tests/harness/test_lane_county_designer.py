"""Rebuild Lane County Nov 3 2026 precinct styles through the ballot designer."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import commit_cmd
from lane_county_proof import (
    CONTEST_COUNT,
    PRECINCT_STYLES,
    contest_by_name,
    parse_lane_county_proof,
    stamp_designer_fields,
)


def _pick(needles: list[str]) -> list[dict]:
    catalog = parse_lane_county_proof()
    return [contest_by_name(catalog, n) for n in needles]


def _commit_contests(
    client: TestClient, contests: list[dict], *, reuse: bool = False
) -> dict[str, str]:
    ids: dict[str, str] = {}
    for c in stamp_designer_fields(contests, reuse=reuse):
        body = {
            "name": c["name"],
            "kind": c["kind"],
            "vote_for": c["vote_for"],
            "write_in": bool(c.get("write_in")),
            "VoteVariation": "n-of-m",
            "VotesAllowed": c["vote_for"],
            "NumberElected": c["vote_for"],
            "HasRotation": False,
        }
        if c.get("group") or c.get("jurisdiction"):
            body["group"] = c.get("group") or c["jurisdiction"]
        if c.get("section"):
            body["section"] = c["section"]
        if c.get("jurisdiction"):
            body["jurisdiction"] = c["jurisdiction"]
        if c.get("PrimaryPartyIds"):
            body["PrimaryPartyIds"] = c["PrimaryPartyIds"]
        if c.get("column_break"):
            body["column_break"] = True
        cid = commit_cmd(client, "DefineContest", body)["contest_id"]
        ids[c["name"]] = cid
        for opt in c["options"]:
            commit_cmd(
                client,
                "DefineOption",
                {
                    "contest_id": cid,
                    "name": opt["name"],
                    "party_id": opt["party_id"],
                    "sequence": opt["sequence"],
                    "party": opt.get("party"),
                },
            )
    return ids


def _assign(client: TestClient, precinct: str, ids: dict[str, str], names: list[str]) -> None:
    for name in names:
        commit_cmd(
            client,
            "AssignStyleContest",
            {"precinct_id": precinct, "contest_id": ids[name]},
        )


def _preview(
    client: TestClient, precinct: str, printed: str, *, party_id: str | None = None
) -> dict:
    params: dict[str, str] = {"printed_code": printed, "precinct_id": precinct}
    if party_id is not None:
        params["party_id"] = party_id
    r = client.get(
        "/queries/BallotFacePreview",
        params=params,
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert r.status_code == 200, r.text
    return r.json()["body"]


def _listed(client: TestClient) -> list[dict]:
    r = client.get("/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"})
    assert r.status_code == 200
    return r.json()["body"]["contests"]


DUNES = PRECINCT_STYLES["lane-dunes"]
OAKRIDGE = PRECINCT_STYLES["lane-oakridge"]


def test_stamp_column_break_on_first_city_contest() -> None:
    stamped = stamp_designer_fields(_pick(["US Senator", "City of Dunes City Mayor"]))
    by_name = {c["name"]: c for c in stamped}
    mayor = contest_by_name(parse_lane_county_proof(), "City of Dunes City Mayor")
    sen = contest_by_name(parse_lane_county_proof(), "US Senator")
    assert by_name[mayor["name"]].get("column_break") is True
    assert not by_name[sen["name"]].get("column_break")


def test_catalog_defines_every_e019_contest(client: TestClient) -> None:
    ids = _commit_contests(client, parse_lane_county_proof(), reuse=True)
    assert len(ids) == CONTEST_COUNT
    listed = _listed(client)
    assert len(listed) == CONTEST_COUNT
    by_name = {c["name"]: c for c in listed}
    dunes_council = contest_by_name(parse_lane_county_proof(), "City of Dunes City Councilor")
    row = by_name[dunes_council["name"]]
    assert row["vote_for"] == 3
    assert row["VoteVariation"] == "n-of-m"
    oak = contest_by_name(parse_lane_county_proof(), "City of Oakridge Councilor")
    assert by_name[oak["name"]]["vote_for"] == 3
    junc = contest_by_name(parse_lane_county_proof(), "City of Junction City Councilor")
    assert by_name[junc["name"]]["vote_for"] == 4


def test_dunes_city_style_vote_for_three_and_local_measure(client: TestClient) -> None:
    needles = list(dict.fromkeys(DUNES + OAKRIDGE + ["Measure 20-388"]))
    ids = _commit_contests(client, _pick(needles))
    dunes_council = contest_by_name(parse_lane_county_proof(), "City of Dunes City Councilor")
    _assign(client, "lane-dunes", ids, [contest_by_name(parse_lane_county_proof(), n)["name"] for n in DUNES])
    _assign(
        client,
        "lane-oakridge",
        ids,
        [contest_by_name(parse_lane_county_proof(), n)["name"] for n in OAKRIDGE],
    )
    dunes = _preview(client, "lane-dunes", "U-LANE-DUNES")
    oak = _preview(client, "lane-oakridge", "U-LANE-OAK")
    dunes_cids = {
        r["contest_id"] for f in dunes["faces"] for r in f["selection_regions"]
    }
    oak_cids = {r["contest_id"] for f in oak["faces"] for r in f["selection_regions"]}
    assert ids[dunes_council["name"]] in dunes_cids
    measure_386 = contest_by_name(parse_lane_county_proof(), "Measure 20-386")["name"]
    measure_387 = contest_by_name(parse_lane_county_proof(), "Measure 20-387")["name"]
    measure_388 = contest_by_name(parse_lane_county_proof(), "Measure 20-388")["name"]
    assert ids[measure_386] in dunes_cids
    assert ids[measure_387] not in dunes_cids
    assert ids[measure_388] not in dunes_cids
    assert ids[measure_387] in oak_cids
    assert ids[measure_386] not in oak_cids
    council_ovals = [
        r
        for f in dunes["faces"]
        for r in f["selection_regions"]
        if r["contest_id"] == ids[dunes_council["name"]]
    ]
    assert len(council_ovals) == 4
    labels = [lab["text"] for f in dunes["faces"] for lab in f.get("labels") or []]
    assert any(
        lab.get("kind") == "title" and lab["text"] == "Official ballot"
        for f in dunes["faces"]
        for lab in f.get("labels") or []
    )
    assert any(
        lab.get("kind") == "jurisdiction" and lab["text"] == "Lane County"
        for f in dunes["faces"]
        for lab in f.get("labels") or []
    )
    assert any(
        lab.get("kind") == "election" and "November 3, 2026" in lab["text"]
        for f in dunes["faces"]
        for lab in f.get("labels") or []
    )
    assert any("Dunes City Councilor" in t for t in labels)
    assert any("Vote for 3" in t for t in labels)
    groups = [
        lab["text"]
        for f in dunes["faces"]
        for lab in f.get("labels") or []
        if lab.get("kind") == "group"
    ]
    assert "Federal offices" in groups
    assert "County offices" in groups
    assert "City offices" in groups
    assert "Lane" not in groups
    assert any("Democrat, Working Families" in t for t in labels)
    assert any(t == "Republican" or t.startswith("Republican") for t in labels)
    sen = contest_by_name(parse_lane_county_proof(), "US Senator")["name"]
    sen_ovals = [
        r
        for f in dunes["faces"]
        for r in f["selection_regions"]
        if r["contest_id"] == ids[sen]
    ]
    assert len(sen_ovals) == 4
    pub = commit_cmd(client, "PublishBallotDefinition", {"precinct_id": "lane-dunes"})
    assert pub["page_count"] >= 1
    png = client.get(
        "/preview/ballot.png",
        params={"printed_code": "U-LANE-DUNES", "precinct_id": "lane-dunes"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert png.status_code == 200, png.text[:200]
    assert png.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_westfir_mayor_write_in_and_oakridge_n_of_m(client: TestClient) -> None:
    west = [
        "US Senator",
        "City of Westfir Mayor",
        "City of Westfir Councilor",
        "City of Oakridge Councilor",
        "City of Junction City Councilor",
    ]
    ids = _commit_contests(client, _pick(west))
    _assign(
        client,
        "lane-westfir",
        ids,
        [
            contest_by_name(parse_lane_county_proof(), n)["name"]
            for n in west[:3]
        ],
    )
    west = _preview(client, "lane-westfir", "U-LANE-WEST")
    mayor = contest_by_name(parse_lane_county_proof(), "City of Westfir Mayor")["name"]
    cid = ids[mayor]
    ovals = [
        r
        for f in west["faces"]
        for r in f["selection_regions"]
        if r["contest_id"] == cid
    ]
    assert {r["option_id"] for r in ovals} == {f"{cid}:write-in"}
    boxes = [b for f in west["faces"] for b in f.get("write_in_boxes") or []]
    assert len(boxes) == 1
    listed = {c["name"]: c for c in _listed(client)}
    oak = contest_by_name(parse_lane_county_proof(), "City of Oakridge Councilor")
    assert listed[oak["name"]]["vote_for"] == 3
    junc = contest_by_name(parse_lane_county_proof(), "City of Junction City Councilor")
    assert listed[junc["name"]]["vote_for"] == 4
