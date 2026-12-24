"""Parse Lane County 2026 proof ballot content into designer commands.

The PDFs are county-wide contest catalogs, not one precinct style. Local
measures and city offices do not appear on every ballot. Closed primary
races carry a party on the office line; the general does not. Yes/No
lines for measures are Oregon convention; the proof does not print those
ovals.
"""

from __future__ import annotations

import re
from itertools import permutations
from pathlib import Path

from emoji_designer import (
    LAB_PARTY_GLYPHS,
    SLOPPY_EXAMPLE_ALLOW_LIST,
    names_are_similar,
)

ROOT = Path(__file__).resolve().parents[2]
PROOF_DIR = ROOT / "third_party" / "lane-county-or"
PROOF_PDF = PROOF_DIR / "GE26_E_019_Web.pdf"
PROOF_TEXT = PROOF_DIR / "GE26_E_019_Web.layout.txt"
PROOF_SHA256 = "e6ff45b981612ff1064a240447595e7697c7ee2d8535cfa0a9c59a790a8e5cb0"
PRIMARY_PDF = PROOF_DIR / "PE26_E_019.pdf"
PRIMARY_TEXT = PROOF_DIR / "PE26_E_019.layout.txt"
PRIMARY_SHA256 = "26a68de04cec11b40f4bd9ed43a68f9a65f265dff374cdc8439d62abe580bd15"

CONTEST_COUNT = 72
FILED_CANDIDATES = 112
PRIMARY_CONTEST_COUNT = 196
PRIMARY_FILED_CANDIDATES = 404

# First city race on each demo style. Designer column_break, not a sheet break.
COLUMN_BREAK_NEEDLES = (
    "City of Dunes City Mayor",
    "City of Oakridge Mayor",
    "City of Westfir Mayor",
    "City of Eugene Councilor Ward 5",
)

PRECINCT_STYLES = {
    "lane-dunes": [
        "US Senator",
        "US Representative, 4th District",
        "Governor",
        "Assessor",
        "Sheriff",
        "City of Dunes City Mayor",
        "City of Dunes City Councilor",
        "Measure 20-386",
    ],
    "lane-oakridge": [
        "US Senator",
        "City of Oakridge Mayor",
        "City of Oakridge Councilor",
        "Measure 20-387",
    ],
    "lane-westfir": [
        "US Senator",
        "City of Westfir Mayor",
        "City of Westfir Councilor",
    ],
    "lane-eugene": [
        "US Senator",
        "US Representative, 4th District",
        "Governor",
        "Assessor",
        "Sheriff",
        "City of Eugene Councilor Ward 5",
        "Measure 20-388",
    ],
}

# Geography plus party: Oregon closed primary. NAV skips partisan races.
PRIMARY_PRECINCT_STYLES = {
    "lane-eugene": [
        "US Senator (Democrat)",
        "US Senator (Republican)",
        "US Representative, 4th District (Democrat)",
        "US Representative, 4th District (Republican)",
        "Governor (Democrat)",
        "Governor (Republican)",
        "Commissioner of the Bureau of Labor and Industries",
        "Sheriff",
        "East Commissioner Position 5",
        "Springfield Commissioner Position 2",
        "City of Eugene Councilor Ward 5",
        "Measure 120",
        "Measure 20-373",
        "Measure 20-380",
        "Measure 20-376",
    ],
    "lane-dunes": [
        "US Senator (Democrat)",
        "US Senator (Republican)",
        "Sheriff",
        "West Commissioner Position 1",
        "Measure 120",
        "Measure 20-373",
        "Measure 20-380",
        "Measure 20-379",
    ],
}

SKIP_NEEDLES = (
    "this report includes",
    "individual ballots",
    "where they live",
    "contact our office",
    "county: lane",
    "proof ballot content",
    "date :",
    "report no",
    "election :",
    "oregon centralized",
    "page :",
    "number of contest",
    "number of filed",
    "contest total",
)
SECTION_HEADS = {
    "federal offices",
    "federal",
    "partisan state offices",
    "statewide partisan",
    "nonpartisan state offices",
    "statewide nonpartisan",
    "county offices",
    "city offices",
    "district offices",
}
PRIMARY_PARTY_LINE = re.compile(
    r"^(?P<title>.+?)\s+(?P<party>Democrat|Republican)\s+Vote for\s+",
    re.I,
)
PRIMARY_PARTY_ABBR = {"democrat": "DEM", "republican": "REP"}
ORDINANCE_MEASURES = frozenset({"20-386", "20-388"})
FILED = re.compile(r"Number Candidates Filed:\s*(\d+)")
MEASURE = re.compile(r"Measure No:\s*(\S+)")
NO_CAND = re.compile(r"No Candidate Filed", re.I)
PARTY_SLUG = (
    ("democrat", "d"),
    ("republican", "r"),
    ("pacific green", "g"),
    ("libertarian", "l"),
    ("progressive", "p"),
    ("independent", "i"),
    ("working families", "wf"),
)


def _lead(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _skip(line: str) -> bool:
    low = line.lower()
    return any(n in low for n in SKIP_NEEDLES)


def _squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _party_id(party: str | None) -> str:
    if not party:
        return "np"
    low = party.lower()
    for needle, slug in PARTY_SLUG:
        if needle in low:
            return slug
    return "np"


def _split_term_tail(line: str) -> tuple[str, str | None]:
    m = re.search(r"^(?P<body>.*?)\s{2,}(?P<tail>Term|Determined)\s*$", line)
    if m and m.group("body").strip():
        return m.group("body").strip(), m.group("tail")
    st = line.strip()
    if st in {"Term", "Determined"}:
        return "", st
    return st, None


def parse_lane_county_primary(text: str | None = None) -> list[dict]:
    """May 19 2026 closed primary catalog (E-019 dated 2026-03-27)."""
    return parse_lane_county_proof(
        text if text is not None else PRIMARY_TEXT.read_text()
    )


def parse_lane_county_proof(text: str | None = None) -> list[dict]:
    """Return contest dicts from a vendored E-019 layout text."""
    raw = (text if text is not None else PROOF_TEXT.read_text()).splitlines()
    lines = [ln.rstrip() for ln in raw]
    contests: list[dict] = []
    i = 0
    jurisdiction: str | None = None
    section: str | None = None
    n = len(lines)

    def next_content(j: int) -> int:
        while j < n:
            ln = lines[j]
            if ln.strip() and ln.strip() != "\f" and not _skip(ln):
                return j
            j += 1
        return j

    while True:
        i = next_content(i)
        if i >= n:
            break
        ln = lines[i]
        s = ln.strip()
        mm = MEASURE.search(s)
        if mm:
            contests.append(
                _read_measure(lines, i, mm.group(1), jurisdiction, section)
            )
            # _read_measure stores next index on the dict
            i = contests[-1].pop("_next")
            continue
        if "Vote for" in ln:
            contests.append(_read_office(lines, i, jurisdiction, section))
            i = contests[-1].pop("_next")
            continue
        if s.lower() in SECTION_HEADS:
            section = _squash(s)
            jurisdiction = None
            i += 1
            continue
        jurisdiction = _squash(s)
        i += 1

    _finalize_names(contests)
    return contests


def _read_measure(
    lines: list[str], i: int, number: str, jurisdiction: str | None, section: str | None
) -> dict:
    n = len(lines)
    i += 1
    field: str | None = None
    buf = {"caption": [], "question": [], "summary": []}
    while i < n:
        ln = lines[i]
        if not ln.strip() or ln.strip() == "\f" or _skip(ln):
            i += 1
            continue
        st = ln.strip()
        if st.startswith("Contest Total") or MEASURE.search(st) or "Vote for" in ln:
            break
        key = None
        rest = st
        low = st.lower()
        if low.startswith("caption:"):
            key, rest = "caption", st.split(":", 1)[1].strip()
        elif low.startswith("question:"):
            key, rest = "question", st.split(":", 1)[1].strip()
        elif low.startswith("summary:"):
            key, rest = "summary", st.split(":", 1)[1].strip()
        elif low.startswith("measure designation:"):
            key, rest = "question", st.split(":", 1)[1].strip()
        elif low.startswith("result of yes:") or low.startswith("result of no:"):
            key, rest = "question", st.split(":", 1)[1].strip()
        if key:
            field = key
            if rest:
                buf[field].append(rest)
            i += 1
            continue
        if field:
            buf[field].append(st)
        i += 1
    caption = _squash(" ".join(buf["caption"])) or None
    question = _squash(" ".join(buf["question"])) or None
    kind = "initiative" if number in ORDINANCE_MEASURES else "proposition"
    name = f"Measure {number}"
    if caption:
        name = f"{name}: {caption}"
    return {
        "name": name,
        "kind": kind,
        "vote_for": 1,
        "term": None,
        "jurisdiction": jurisdiction,
        "section": section,
        "measure_no": number,
        "caption": caption,
        "question": question,
        "primary_party": None,
        "options": [
            {"name": "Yes", "party": None},
            {"name": "No", "party": None},
        ],
        "write_in": False,
        "filed": None,
        "_next": i,
    }


def _read_office(
    lines: list[str], i: int, jurisdiction: str | None, section: str | None
) -> dict:
    ln = lines[i]
    primary_party: str | None = None
    pm = PRIMARY_PARTY_LINE.search(ln)
    if pm:
        primary_party = pm.group("party").title()
        left = pm.group("title")
        right = re.split(r"\s+Vote for\s+", ln, maxsplit=1)[1]
    else:
        left, right = re.split(r"\s+Vote for\s+", ln, maxsplit=1)
    title = left.strip().rstrip(" -")
    rm = re.match(r"(\d+)\s*(.*)$", right.strip())
    if not rm:
        raise ValueError(f"missing vote_for on {ln!r}")
    vote_for = int(rm.group(1))
    term = rm.group(2).strip()
    n = len(lines)
    i += 1
    while i < n:
        nxt = lines[i]
        if not nxt.strip() or _skip(nxt):
            i += 1
            continue
        if (
            "Vote for" in nxt
            or MEASURE.search(nxt.strip())
            or FILED.search(nxt)
            or nxt.strip().startswith("Contest Total")
            or NO_CAND.search(nxt)
        ):
            break
        st = nxt.strip()
        if st in {"Term", "Determined"}:
            term = _squash(f"{term} {st}")
            i += 1
            continue
        # Candidate column is ~11 spaces; title wrap is ~9.
        if _lead(nxt) >= 10:
            break
        if primary_party and st.lower() in {"democrat", "republican"}:
            i += 1
            continue
        body, tail = _split_term_tail(nxt)
        if tail:
            term = _squash(f"{term} {tail}")
        if body:
            title = _squash(f"{title} {body}")
        i += 1
    options: list[dict] = []
    filed: int | None = None
    write_in = False
    while i < n:
        nxt = lines[i]
        if not nxt.strip() or _skip(nxt):
            i += 1
            continue
        if (
            "Vote for" in nxt
            or MEASURE.search(nxt.strip())
            or nxt.strip().startswith("Contest Total")
        ):
            break
        fm = FILED.search(nxt)
        if fm:
            filed = int(fm.group(1))
            i += 1
            break
        if NO_CAND.search(nxt):
            write_in = True
            i += 1
            continue
        st = nxt.strip()
        ind = _lead(nxt)
        if options and ind > 20 and not re.search(r"[A-Z][a-z]+ [A-Z]", st):
            options[-1]["party"] = _squash(f"{options[-1]['party'] or ''} {st}")
            i += 1
            continue
        parts = re.split(r"\s{2,}", st, maxsplit=1)
        name = parts[0].strip()
        party = parts[1].strip() if len(parts) > 1 else None
        if not party:
            party = None
        options.append({"name": name, "party": party})
        i += 1
    if primary_party and title.lower() in {"democrat", "republican"}:
        primary_party = title.title()
        title = "Precinct Committee Person"
    if (
        title.lower().startswith("precinct committee person")
        and jurisdiction
        and re.fullmatch(r"\d+", jurisdiction)
    ):
        title = f"Precinct Committee Person {jurisdiction}"
    if primary_party:
        title = f"{title} ({primary_party})"
    return {
        "name": _squash(title),
        "kind": "candidate_office",
        "vote_for": vote_for,
        "term": _squash(term) or None,
        "jurisdiction": jurisdiction,
        "section": section,
        "primary_party": primary_party,
        "measure_no": None,
        "caption": None,
        "question": None,
        "options": options,
        "write_in": write_in or (filed == 0),
        "filed": filed,
        "_next": i,
    }


def _finalize_names(contests: list[dict]) -> None:
    for c in contests:
        name = c["name"]
        if name.startswith("Director,") and c.get("jurisdiction"):
            name = f"{c['jurisdiction']} {name}"
        term = c.get("term") or ""
        if "Unexpired" in term or "Determined" in term:
            name = f"{name} ({term})"
        c["name"] = _squash(name)
    counts: dict[str, int] = {}
    for c in contests:
        counts[c["name"]] = counts.get(c["name"], 0) + 1
    used: dict[str, int] = {}
    for c in contests:
        base = c["name"]
        if counts[base] == 1:
            continue
        used[base] = used.get(base, 0) + 1
        extra = c.get("term") or str(used[base])
        c["name"] = _squash(f"{base} ({extra})")


def sequence_pool(length: int = 2) -> list[list[str]]:
    return [list(p) for p in permutations(SLOPPY_EXAMPLE_ALLOW_LIST, length)]


def primary_party_ids(contest: dict) -> list[str] | None:
    party = contest.get("primary_party")
    if not party:
        return None
    slug = PRIMARY_PARTY_ABBR.get(party.lower())
    return [slug] if slug else None


def party_id_for(option: dict, contest: dict | None = None) -> str:
    if option["name"] in {"Yes", "No"}:
        return "measure"
    slug = _party_id(option.get("party"))
    if slug == "np" and contest is not None:
        if contest.get("primary_party"):
            return _party_id(contest["primary_party"])
        return f"np:{contest['name']}"
    return slug


def stamp_designer_fields(
    contests: list[dict], *, reuse: bool = False
) -> list[dict]:
    """Copy catalog rows and attach party_id plus distinctive sequences.

    Slot 0 is one glyph per party_id so a precinct style that mixes federal
    and city races still passes the designer party_slot check. Nonpartisan
    offices get their own party_id so n-of-m councils are not capped at
    eight county-wide. A closed primary Governor field can exceed eight
    same-party names; then slot 2 of a three-glyph sequence distinguishes
    them. `reuse` is for a catalog-only define (too many Democrats for
    nine glyphs); do not layout that catalog as one style.
    """
    unused = sequence_pool(2)
    glyph_for: dict[str, str] = {}
    out: list[dict] = []
    length = 2

    def take(pid: str) -> list[str]:
        nonlocal length
        reserved = set(LAB_PARTY_GLYPHS.values())
        if pid not in glyph_for:
            pinned = LAB_PARTY_GLYPHS.get(pid)
            if pinned:
                glyph_for[pid] = pinned
            else:
                remaining: dict[str, int] = {}
                for s in unused:
                    if s[0] in reserved:
                        continue
                    remaining[s[0]] = remaining.get(s[0], 0) + 1
                if not remaining:
                    unused.extend(sequence_pool(length))
                    for s in unused:
                        if s[0] in reserved:
                            continue
                        remaining[s[0]] = remaining.get(s[0], 0) + 1
                glyph_for[pid] = max(remaining, key=remaining.get)
        g = glyph_for[pid]
        for i, s in enumerate(unused):
            if s[0] == g:
                return unused.pop(i)
        if length < 3:
            length = 3
            unused.extend(sequence_pool(3))
            for i, s in enumerate(unused):
                if s[0] == g:
                    return unused.pop(i)
        if reuse:
            for s in sequence_pool(2):
                if s[0] == g:
                    return s
        raise ValueError(f"no unused sequence left for party {pid} glyph {g}")

    for c in contests:
        stamped = {**c, "options": []}
        if any(n in (c.get("name") or "") for n in COLUMN_BREAK_NEEDLES):
            stamped["column_break"] = True
        ids = primary_party_ids(c)
        if ids:
            stamped["PrimaryPartyIds"] = ids
        named = [
            (i, str(opt.get("name") or ""))
            for i, opt in enumerate(c["options"])
            if not opt.get("write_in")
        ]
        need: set[int] = set()
        for a, (_, na) in enumerate(named):
            for b, (_, nb) in enumerate(named[a + 1 :], start=a + 1):
                if names_are_similar(na, nb):
                    need.add(named[a][0])
                    need.add(named[b][0])
        for i, opt in enumerate(c["options"]):
            pid = party_id_for(opt, c)
            seq = take(pid) if i in need else []
            stamped["options"].append({**opt, "party_id": pid, "sequence": seq})
        out.append(stamped)
    return out


def designer_commands(contests: list[dict] | None = None) -> list[tuple[str, dict]]:
    """DefineContest / DefineOption bodies for the catalog (no style yet)."""
    catalog = stamp_designer_fields(
        contests if contests is not None else parse_lane_county_proof()
    )
    cmds: list[tuple[str, dict]] = []
    for c in catalog:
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
        cmds.append(("DefineContest", body))
        for opt in c["options"]:
            cmds.append(
                (
                    "DefineOption",
                    {
                        "name": opt["name"],
                        "party_id": opt["party_id"],
                        "sequence": opt["sequence"],
                        "party": opt.get("party"),
                    },
                )
            )
    return cmds


def contest_by_name(contests: list[dict], needle: str) -> dict:
    hits = [c for c in contests if needle in c["name"]]
    if len(hits) != 1:
        names = [c["name"] for c in hits]
        raise KeyError(f"{needle!r} matched {len(hits)}: {names}")
    return hits[0]


def named_candidates(contests: list[dict]) -> list[str]:
    names: list[str] = []
    for c in contests:
        if c["kind"] != "candidate_office":
            continue
        names.extend(o["name"] for o in c["options"])
    return names
