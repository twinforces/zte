"""Lane County May 19 2026 closed primary: catalog plus DEM/GOP/NAV styles."""

from __future__ import annotations

import hashlib

from fastapi.testclient import TestClient

from http_helpers import commit_cmd
from lane_county_proof import (
    PRIMARY_CONTEST_COUNT,
    PRIMARY_FILED_CANDIDATES,
    PRIMARY_PDF,
    PRIMARY_PRECINCT_STYLES,
    PRIMARY_SHA256,
    PRIMARY_TEXT,
    contest_by_name,
    named_candidates,
    parse_lane_county_primary,
    stamp_designer_fields,
)
from primary_style import contest_visible_to_party


def test_vendored_primary_proof_pdf_hash() -> None:
    assert PRIMARY_PDF.is_file()
    digest = hashlib.sha256(PRIMARY_PDF.read_bytes()).hexdigest()
    assert digest == PRIMARY_SHA256
    assert PRIMARY_TEXT.is_file()


def test_parse_matches_primary_e019_counts() -> None:
    contests = parse_lane_county_primary()
    assert len(contests) == PRIMARY_CONTEST_COUNT
    assert len(named_candidates(contests)) == PRIMARY_FILED_CANDIDATES
    names = [c["name"] for c in contests]
    assert len(names) == len(set(names))
    dem = contest_by_name(contests, "US Senator (Democrat)")
    gop = contest_by_name(contests, "US Senator (Republican)")
    assert [o["name"] for o in dem["options"]] == ["Jeff Merkley", "Paul Damian Wells"]
    assert "David Brock Smith" in [o["name"] for o in gop["options"]]
    assert "Jeff Merkley" not in [o["name"] for o in gop["options"]]
    east = contest_by_name(contests, "East Commissioner Position 5")
    assert [o["name"] for o in east["options"]] == [
        "Heather Buch",
        "Jake Pelroy",
        "Bob Zybach",
    ]
    assert east.get("primary_party") is None
    gov_r = contest_by_name(contests, "Governor (Republican)")
    assert len(gov_r["options"]) == 14
    assert contest_by_name(contests, "Measure 20-373")["kind"] == "proposition"
    assert contest_by_name(contests, "Measure 120")["measure_no"] == "120"
    measures = {c["measure_no"] for c in contests if c["measure_no"]}
    assert measures >= {
        "120",
        "20-373",
        "20-380",
        "20-376",
        "20-377",
        "20-381",
        "20-379",
        "20-382",
        "20-378",
        "20-383",
        "20-385",
        "20-384",
    }
    pcp = [c for c in contests if c["name"].startswith("Precinct Committee Person")]
    assert len(pcp) > 100
    assert all(c.get("primary_party") in {"Democrat", "Republican"} for c in pcp)


def test_closed_primary_visibility_helper() -> None:
    catalog = stamp_designer_fields(parse_lane_county_primary(), reuse=True)
    sen_d = contest_by_name(catalog, "US Senator (Democrat)")
    sen_r = contest_by_name(catalog, "US Senator (Republican)")
    sheriff = contest_by_name(catalog, "Sheriff")
    assert sen_d["PrimaryPartyIds"] == ["DEM"]
    assert sen_r["PrimaryPartyIds"] == ["REP"]
    assert not sen_d.get("PrimaryPartyIds") is None
    assert contest_visible_to_party(sen_d, "DEM")
    assert not contest_visible_to_party(sen_d, "REP")
    assert not contest_visible_to_party(sen_d, "NAV")
    assert contest_visible_to_party(sen_r, "REP")
    assert not contest_visible_to_party(sen_r, "DEM")
    assert contest_visible_to_party(sheriff, "DEM")
    assert contest_visible_to_party(sheriff, "NAV")
    assert contest_visible_to_party(sheriff, None)


def _commit_slice(client: TestClient, names: list[str]) -> dict[str, str]:
    catalog = parse_lane_county_primary()
    picked = [contest_by_name(catalog, n) for n in names]
    ids: dict[str, str] = {}
    for c in stamp_designer_fields(picked):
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


def _assign(client: TestClient, precinct: str, ids: dict[str, str]) -> None:
    for cid in ids.values():
        commit_cmd(
            client,
            "AssignStyleContest",
            {"precinct_id": precinct, "contest_id": cid},
        )


def _cids(book: dict) -> set[str]:
    return {r["contest_id"] for f in book["faces"] for r in f["selection_regions"]}


def _preview(
    client: TestClient, precinct: str, printed: str, party_id: str | None
) -> dict:
    params = {"printed_code": printed, "precinct_id": precinct}
    if party_id is not None:
        params["party_id"] = party_id
    r = client.get(
        "/queries/BallotFacePreview",
        params=params,
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert r.status_code == 200, r.text
    return r.json()["body"]


def test_eugene_primary_splits_dem_gop_nav(client: TestClient) -> None:
    names = PRIMARY_PRECINCT_STYLES["lane-eugene"]
    ids = _commit_slice(client, names)
    _assign(client, "lane-eugene", ids)
    catalog = parse_lane_county_primary()
    sen_d = contest_by_name(catalog, "US Senator (Democrat)")["name"]
    sen_r = contest_by_name(catalog, "US Senator (Republican)")["name"]
    sheriff = contest_by_name(catalog, "Sheriff")["name"]
    east = contest_by_name(catalog, "East Commissioner Position 5")["name"]
    m373 = contest_by_name(catalog, "Measure 20-373")["name"]
    m376 = contest_by_name(catalog, "Measure 20-376")["name"]
    m120 = contest_by_name(catalog, "Measure 120")["name"]
    both = _cids(_preview(client, "lane-eugene", "U-PE-BOTH", None))
    assert ids[sen_d] in both and ids[sen_r] in both
    dem = _cids(_preview(client, "lane-eugene", "U-PE-DEM", "DEM"))
    gop = _cids(_preview(client, "lane-eugene", "U-PE-GOP", "REP"))
    nav = _cids(_preview(client, "lane-eugene", "U-PE-NAV", "NAV"))
    assert ids[sen_d] in dem and ids[sen_r] not in dem
    assert ids[sen_r] in gop and ids[sen_d] not in gop
    assert ids[sen_d] not in nav and ids[sen_r] not in nav
    for bucket in (dem, gop, nav):
        assert ids[sheriff] in bucket
        assert ids[east] in bucket
        assert ids[m373] in bucket
        assert ids[m376] in bucket
        assert ids[m120] in bucket
    labels = [
        lab["text"]
        for f in _preview(client, "lane-eugene", "U-PE-DEM", "DEM")["faces"]
        for lab in f.get("labels") or []
    ]
    assert any("Merkley" in t for t in labels)
    assert not any("Brock Smith" in t or "Brent Barker" in t for t in labels)


def test_dunes_primary_skips_eugene_charter(client: TestClient) -> None:
    needles = list(
        dict.fromkeys(
            PRIMARY_PRECINCT_STYLES["lane-dunes"]
            + PRIMARY_PRECINCT_STYLES["lane-eugene"]
        )
    )
    ids = _commit_slice(client, needles)
    catalog = parse_lane_county_primary()
    dunes_names = [
        contest_by_name(catalog, n)["name"]
        for n in PRIMARY_PRECINCT_STYLES["lane-dunes"]
    ]
    for name in dunes_names:
        commit_cmd(
            client,
            "AssignStyleContest",
            {"precinct_id": "lane-dunes", "contest_id": ids[name]},
        )
    dem = _cids(_preview(client, "lane-dunes", "U-PE-DUNES", "DEM"))
    m376 = contest_by_name(catalog, "Measure 20-376")["name"]
    m379 = contest_by_name(catalog, "Measure 20-379")["name"]
    west = contest_by_name(catalog, "West Commissioner Position 1")["name"]
    east = contest_by_name(catalog, "East Commissioner Position 5")["name"]
    assert ids[m379] in dem
    assert ids[m376] not in dem
    assert ids[west] in dem
    assert ids[east] not in dem
