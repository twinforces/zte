"""Static Lane 2026 ballot index: location, then party. Not 196 letter scans."""

from __future__ import annotations

import html
from pathlib import Path

from lane_county_proof import (
    PRECINCT_STYLES,
    PRIMARY_PRECINCT_STYLES,
    parse_lane_county_primary,
    parse_lane_county_proof,
    stamp_designer_fields,
)
from primary_style import group_contests

ROOT = Path(__file__).resolve().parents[2]
GALLERY = ROOT / "docs" / "demo" / "lane"

GE_SHOTS = {
    "lane-dunes": [
        ("../shots/lane-dunes-p1-web.png", "../shots/lane-dunes-p1.png", "Dunes City p. 1"),
        ("../shots/lane-dunes-p2-web.png", "../shots/lane-dunes-p2.png", "Dunes City p. 2"),
    ],
    "lane-oakridge": [
        ("../shots/lane-oakridge-p1-web.png", "../shots/lane-oakridge-p1.png", "Oakridge p. 1"),
        ("../shots/lane-oakridge-p2-web.png", "../shots/lane-oakridge-p2.png", "Oakridge p. 2"),
    ],
    "lane-westfir": [
        ("../shots/lane-westfir-p1-web.png", "../shots/lane-westfir-p1.png", "Westfir write-in mayor"),
    ],
    "lane-eugene": [
        ("../shots/lane-eugene-p1-web.png", "../shots/lane-eugene-p1.png", "Eugene p. 1"),
        ("../shots/lane-eugene-p2-web.png", "../shots/lane-eugene-p2.png", "Eugene p. 2"),
    ],
}

PLACE_LABEL = {
    "lane-dunes": "Dunes City",
    "lane-oakridge": "Oakridge",
    "lane-westfir": "Westfir",
    "lane-eugene": "Eugene",
}


def _esc(s: str) -> str:
    return html.escape(s, quote=True)


def _page(title: str, kicker: str, body: str, css: str = "../demo.css") -> str:
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{_esc(title)}</title>
    <link rel="stylesheet" href="{css}" />
  </head>
  <body>
    <main>
      <p class="kicker">{_esc(kicker)}</p>
      {body}
    </main>
  </body>
</html>
"""


def _contest_list_html(contests: list[dict], *, open_small: bool = True) -> str:
    parts = ['<div class="catalog">']
    for loc in group_contests(contests):
        opened = " open" if open_small and loc["count"] <= 8 else ""
        if loc["location"].lower().startswith("precinct committee"):
            opened = ""
        parts.append(
            f'<details class="place"{opened}><summary>{_esc(loc["location"])} '
            f'<span class="muted">({loc["count"]})</span></summary>'
        )
        show_party = len(loc["parties"]) > 1 or loc["parties"][0]["party"] != "all"
        for party in loc["parties"]:
            if show_party:
                parts.append(f'<h3>{_esc(party["label"])}</h3>')
            parts.append("<ul>")
            for c in party["contests"]:
                extra = ""
                if c.get("vote_for") and c["vote_for"] != 1:
                    extra = f' · vote for {int(c["vote_for"])}'
                parts.append(f'<li>{_esc(c["name"])}{extra}</li>')
            parts.append("</ul>")
        parts.append("</details>")
    parts.append("</div>")
    return "\n".join(parts)


def _figures(shots: list[tuple[str, str, str]]) -> str:
    bits = []
    for web, full, cap in shots:
        bits.append(
            f"""<figure class="sheet">
          <img src="{_esc(web)}" alt="{_esc(cap)}" />
          <figcaption>{_esc(cap)}. <a href="{_esc(full)}">print PNG</a>.</figcaption>
        </figure>"""
        )
    return "\n".join(bits)


def write_lane_gallery(out: Path | None = None) -> Path:
    dest = out or GALLERY
    dest.mkdir(parents=True, exist_ok=True)
    general = stamp_designer_fields(parse_lane_county_proof(), reuse=True)
    primary = stamp_designer_fields(parse_lane_county_primary(), reuse=True)

    dest.joinpath("index.html").write_text(
        _page(
            "ZTE · Lane County 2026 ballots",
            "Lane County · 2026",
            f"""
      <h1>Ballots by place, then by party</h1>
      <p class="lede">
        The county-wide proof is a catalog, not one sheet. November is open:
        one Senate race with every qualified party. May is closed: Democrat,
        Republican, and non-affiliated sheets for the same address.
        This is not a live election.
      </p>
      <nav>
        <a href="../index.html">Gallery</a>
        <a href="ge26.html">November 3 general</a>
        <a href="pe26.html">May 19 primary</a>
        <a href="pe26-catalog.html">Primary catalog</a>
      </nav>
      <div class="cards">
        <a class="card" href="ge26.html">
          <h2>November 3 2026 general</h2>
          <p>{len(general)} contests. Precinct styles, not one stacked book.</p>
        </a>
        <a class="card" href="pe26.html">
          <h2>May 19 2026 primary</h2>
          <p>{len(primary)} contests. Open a place, then a party. Not {len(primary)} images.</p>
        </a>
      </div>
""",
        )
    )

    ge_cards = []
    for pid, names in PRECINCT_STYLES.items():
        ge_cards.append(
            f"""<a class="card" href="ge26-{pid.split('-', 1)[1]}.html">
          <h2>{_esc(PLACE_LABEL[pid])}</h2>
          <p>{len(names)} races on this style. Letter faces live on the next page.</p>
        </a>"""
        )
    dest.joinpath("ge26.html").write_text(
        _page(
            "ZTE · November 3 2026 · Lane",
            "Lane County · general",
            f"""
      <h1>November 3 2026 general</h1>
      <p class="lede">
        Open primary is over. One contest list per address. Local measures stay
        on the city that asked for them.
      </p>
      <nav>
        <a href="index.html">2026 ballots</a>
        <a href="ge26-catalog.html">Full catalog by place</a>
        <a href="pe26.html">May primary</a>
        <a href="../index.html">Gallery</a>
      </nav>
      <div class="cards">
        {"".join(ge_cards)}
      </div>
""",
        )
    )
    for pid, shots in GE_SHOTS.items():
        slug = pid.split("-", 1)[1]
        names = PRECINCT_STYLES[pid]
        dest.joinpath(f"ge26-{slug}.html").write_text(
            _page(
                f"ZTE · {PLACE_LABEL[pid]} · November 3 2026",
                "Lane County · general · " + PLACE_LABEL[pid],
                f"""
      <h1>{_esc(PLACE_LABEL[pid])}</h1>
      <p class="lede">One image per letter side. Not the county-wide catalog.</p>
      <nav>
        <a href="ge26.html">November precincts</a>
        <a href="index.html">2026 ballots</a>
      </nav>
      <ul>{"".join(f"<li>{_esc(n)}</li>" for n in names)}</ul>
      {_figures(shots)}
""",
            )
        )

    pe_cards = []
    for pid, names in PRIMARY_PRECINCT_STYLES.items():
        slug = pid.split("-", 1)[1]
        pe_cards.append(
            f"""<a class="card" href="pe26-{slug}.html">
          <h2>{_esc(PLACE_LABEL[pid])}</h2>
          <p>Democrat, Republican, and non-affiliated views of the same geography.</p>
        </a>"""
        )
    dest.joinpath("pe26.html").write_text(
        _page(
            "ZTE · May 19 2026 · Lane",
            "Lane County · closed primary",
            f"""
      <h1>May 19 2026 primary</h1>
      <p class="lede">
        Pick a place, then a party. Non-affiliated voters keep judges,
        commissioners, and measures. The {len(primary)}-race proof is an
        outline, not a contact sheet.
      </p>
      <nav>
        <a href="index.html">2026 ballots</a>
        <a href="pe26-catalog.html">Full catalog by place</a>
        <a href="ge26.html">November general</a>
      </nav>
      <div class="cards">
        {"".join(pe_cards)}
      </div>
""",
        )
    )
    dest.joinpath("pe26-catalog.html").write_text(
        _page(
            "ZTE · May 19 2026 catalog · Lane",
            "Lane County · closed primary · catalog",
            f"""
      <h1>Primary catalog, nested</h1>
      <p class="lede">
        {_esc(str(len(primary)))} contests from E-019. Expand a place. Party
        headings appear only where Democrat and Republican nominating races
        both live. Precinct committee person stays closed. Zero letter scans
        on this page.
      </p>
      <nav>
        <a href="pe26.html">Primary places</a>
        <a href="index.html">2026 ballots</a>
      </nav>
      {_contest_list_html(primary, open_small=True)}
""",
        )
    )
    for pid, names in PRIMARY_PRECINCT_STYLES.items():
        slug = pid.split("-", 1)[1]
        picked = []
        for n in names:
            hits = [c for c in primary if n in c["name"]]
            picked.append(hits[0] if hits else {"name": n, "vote_for": 1})
        dest.joinpath(f"pe26-{slug}.html").write_text(
            _page(
                f"ZTE · {PLACE_LABEL[pid]} · May 19 2026",
                "Lane County · closed primary · " + PLACE_LABEL[pid],
                f"""
      <h1>{_esc(PLACE_LABEL[pid])}</h1>
      <p class="lede">
        Same geography. Three affiliations. Images wait until a style is
        published; this page is the contest nest.
      </p>
      <nav>
        <a href="pe26.html">Primary places</a>
        <a href="pe26-catalog.html">Full catalog</a>
      </nav>
      {_contest_list_html(picked, open_small=True)}
""",
            )
        )
    dest.joinpath("ge26-catalog.html").write_text(
        _page(
            "ZTE · November 3 2026 catalog · Lane",
            "Lane County · general · catalog",
            f"""
      <h1>General catalog, nested</h1>
      <p class="lede">
        {_esc(str(len(general)))} contests. No party split: Oregon’s general is
        open. Expand a place. Not one page of every letter face.
      </p>
      <nav>
        <a href="ge26.html">November precincts</a>
        <a href="index.html">2026 ballots</a>
      </nav>
      {_contest_list_html(general, open_small=True)}
""",
        )
    )
    return dest
