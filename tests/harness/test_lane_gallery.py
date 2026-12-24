"""Lane 2026 gallery is nested. The primary catalog is not 196 images."""

from __future__ import annotations

import re

from lane_county_proof import PRIMARY_CONTEST_COUNT, parse_lane_county_primary
from lane_gallery import write_lane_gallery
from primary_style import group_contests


def test_primary_groups_place_then_party(tmp_path) -> None:
    catalog = parse_lane_county_primary()
    grouped = group_contests(catalog)
    assert sum(g["count"] for g in grouped) == PRIMARY_CONTEST_COUNT
    federal = next(g for g in grouped if "Federal" in g["location"])
    assert {p["party"] for p in federal["parties"]} >= {"DEM", "REP"}
    pcp = next(g for g in grouped if g["location"].startswith("Precinct committee"))
    assert pcp["count"] > 100
    dest = write_lane_gallery(tmp_path)
    html = (dest / "pe26-catalog.html").read_text()
    assert html.count("<img") == 0
    assert html.count("<details") >= 8
    assert "US Senator (Democrat)" in html
    assert "US Senator (Republican)" in html
    assert re.search(r"Precinct committee person", html)
    index = (dest / "index.html").read_text()
    assert "pe26-catalog.html" in index
    ge = (dest / "ge26-dunes.html").read_text()
    assert ge.count("<img") == 2


def test_federal_location_name() -> None:
    locs = {g["location"] for g in group_contests(parse_lane_county_primary())}
    assert any("Federal" in n for n in locs)
