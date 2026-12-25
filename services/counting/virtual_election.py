"""Virtual Lane election: comic roll → marked occupancy sheets → shuffle → count.

Skip the scanner. Paint ovals from a known wire, scrub one stray, permute
with the virtual shuffler, then run the Go and Rust occupancy CLIs.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from comic_voters import comic_person, comic_roll, vri_name
from lane_county_proof import PRECINCT_STYLES, contest_by_name, parse_lane_county_proof, stamp_designer_fields
from layout import HEIGHT, layout_style, paint_png, stamp_book
from nist_out import counter_report, occupancy_err
from orient import canonicalize_then_strip
from scan_issues import abuse_scan
from stray import detect_stray
from virtual_shuffle import virtual_shuffle

ROOT = Path(__file__).resolve().parents[2]
GO_BIN = ROOT / "services" / "counters" / "go" / "build" / "zte-counter-go"
RUST_BIN = ROOT / "services" / "counters" / "rust" / "target" / "release" / "zte-counter-rust"
CPP_BIN = ROOT / "services" / "counters" / "cpp" / "build" / "zte-counter-cpp"
GO_BUILD = ROOT / "services" / "counters" / "go" / "build.sh"
RUST_BUILD = ROOT / "services" / "counters" / "rust" / "build.sh"
CPP_BUILD = ROOT / "services" / "counters" / "cpp" / "build.sh"
STAMP = "2026-12-18T16:00:00Z"
SET_ID = "virtual-lane"
THRESHOLD = os.environ.get("ZTE_MARK_FILL_THRESHOLD", "0.10")
SHOTS = ROOT / "docs" / "demo" / "shots"
DEMO_MARKED = (
    ("Iron Man", "lane-dunes"),
    ("Doctor Doom", "lane-oakridge"),
    ("Black Panther", "lane-westfir"),
    ("Captain America", "lane-eugene"),
)


def _progress(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "x"


def _with_ids(contest: dict) -> dict:
    row = deepcopy(contest)
    row["id"] = slug(row["name"])
    if not row.get("group") and row.get("jurisdiction"):
        row["group"] = row["jurisdiction"]
    for opt in row["options"]:
        opt["id"] = slug(f"{row['id']}:{opt['name']}")
    return row


def catalog_contests() -> dict[str, dict]:
    catalog = parse_lane_county_proof()
    needles: list[str] = []
    for names in PRECINCT_STYLES.values():
        needles.extend(names)
    unique = list(dict.fromkeys(needles))
    stamped = stamp_designer_fields([contest_by_name(catalog, n) for n in unique])
    return {c["name"]: _with_ids(c) for c in stamped}


def precinct_spec(precinct: str, by_name: dict[str, dict]) -> dict:
    catalog = parse_lane_county_proof()
    contests = [
        by_name[contest_by_name(catalog, n)["name"]] for n in PRECINCT_STYLES[precinct]
    ]
    return {
        "ballot_style_id": precinct,
        "instrument": "Official ballot",
        "jurisdiction": "Lane County",
        "election": "November 3, 2026 General Election",
        "title": f"Lane County · {precinct}",
        "contests": contests,
    }


def style_books() -> dict[str, dict]:
    by_name = catalog_contests()
    books: dict[str, dict] = {}
    for precinct in PRECINCT_STYLES:
        book, errors = layout_style(precinct_spec(precinct, by_name))
        if errors or book is None:
            raise RuntimeError(f"{precinct} layout: {errors}")
        books[precinct] = book
    return books


def assign_roll(
    *,
    limit: int | None = None,
    people: list[dict] | None = None,
) -> list[dict]:
    precincts = list(PRECINCT_STYLES)
    roll = people if people is not None else comic_roll()
    if limit is not None and limit > 0:
        roll = roll[:limit]
    out = []
    for i, person in enumerate(roll):
        out.append(
            {
                **person,
                "precinct_id": precincts[i % len(precincts)],
                "printed_code": f"aaaaaaaa-bbbb-4ccc-8ddd-{i:012d}",
            }
        )
    return out


def _contest_boxes(book: dict) -> dict[str, list[dict]]:
    by: dict[str, list[dict]] = {}
    for face in book.get("faces") or []:
        for r in face.get("selection_regions") or []:
            by.setdefault(r["contest_id"], []).append(r)
    return by


def choose_marks(book: dict, voter_key: str, contests: list[dict]) -> set[str]:
    """Deterministic occupancy. Not a voter preference model."""
    marked: set[str] = set()
    for cid, boxes in _contest_boxes(book).items():
        ordinary = [b for b in boxes if ":write-in" not in (b.get("option_id") or "")]
        write_ins = [b for b in boxes if ":write-in" in (b.get("option_id") or "")]
        vf = 1
        for c in contests:
            if c.get("id") == cid:
                vf = int(c.get("vote_for") or 1)
                break
        digest = hashlib.sha256(f"{voter_key}:{cid}".encode()).digest()
        n = int.from_bytes(digest[:2], "big")
        if ordinary and n % 11 == 0 and write_ins:
            marked.add(write_ins[0]["option_id"])
            continue
        if not ordinary:
            if write_ins:
                marked.add(write_ins[0]["option_id"])
            continue
        if n % 7 == 0:
            continue
        take = min(vf, len(ordinary))
        order = sorted(
            ordinary,
            key=lambda b: hashlib.sha256(
                f"{voter_key}:{b['option_id']}".encode()
            ).hexdigest(),
        )
        for b in order[:take]:
            marked.add(b["option_id"])
    return marked


def intended_wire(book: dict, ballot_id: str, marked: set[str]) -> dict:
    marks = []
    for face in book.get("faces") or []:
        for r in face.get("selection_regions") or []:
            oid = r["option_id"]
            marks.append(
                {"option_id": oid, "state": "mark" if oid in marked else "no_mark"}
            )
    marks.sort(key=lambda m: m["option_id"])
    return {"@type": "ZTE.WireBallot", "ballot_id": ballot_id, "marks": marks}


def geometry_for_face(face: dict, vote_for: dict[str, int]) -> dict:
    regions = [
        {
            "option_id": r["option_id"],
            "contest_id": r["contest_id"],
            "x": r["x"],
            "y": r["y"],
            "width": r["width"],
            "height": r["height"],
        }
        for r in face.get("selection_regions") or []
    ]
    vf = {
        r["contest_id"]: vote_for.get(r["contest_id"], 1)
        for r in regions
        if r.get("contest_id")
    }
    return {"vote_for": vf, "regions": regions}


def contests_vote_for(contests: list[dict]) -> dict[str, int]:
    return {c["id"]: int(c.get("vote_for") or 1) for c in contests}


def write_web_png(png: bytes, dest: Path) -> None:
    im = Image.open(BytesIO(png))
    w, h = im.size
    web = im.resize((900, max(1, int(h * 900 / w))), Image.Resampling.LANCZOS)
    web.save(dest, format="PNG")


def demo_u(catalog_name: str) -> str:
    h = hashlib.sha256(catalog_name.encode()).hexdigest()[:12]
    return f"aaaaaaaa-bbbb-4ccc-8ddd-{h}"


def export_demo_marked(dest: Path | None = None) -> list[dict]:
    """A few filled faces for the public gallery. Not the thousand-sheet pile."""
    dest = dest or SHOTS
    dest.mkdir(parents=True, exist_ok=True)
    books = style_books()
    by_name = catalog_contests()
    proof = parse_lane_county_proof()
    written: list[dict] = []
    for catalog, precinct in DEMO_MARKED:
        person = comic_person(catalog)
        if person is None:
            raise RuntimeError(f"not on the comic roll: {catalog}")
        contests = [
            by_name[contest_by_name(proof, n)["name"]] for n in PRECINCT_STYLES[precinct]
        ]
        u = demo_u(catalog)
        book = stamp_book(books[precinct], u)
        marked_ids = choose_marks(book, catalog, contests)
        stem = f"marked-{slug(catalog)}-{precinct.removeprefix('lane-')}"
        for face in book["faces"]:
            page = int(face.get("page") or 1)
            png = paint_png(face, marked_ids)
            full = dest / f"{stem}-p{page}.png"
            web = dest / f"{stem}-p{page}-web.png"
            full.write_bytes(png)
            write_web_png(png, web)
            written.append(
                {
                    "catalog_name": catalog,
                    "full_name": vri_name(person)["FullName"],
                    "precinct_id": precinct,
                    "page": page,
                    "png": str(full),
                    "web": str(web),
                }
            )
    return written


def scribble(png: bytes) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    d = ImageDraw.Draw(im)
    y = min(HEIGHT // 2, im.size[1] - 40)
    d.line([(40, y), (220, y + 40)], fill=0, width=10)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def paint_sheets(
    voter: dict,
    style: dict,
    contests: list[dict],
    dest: Path,
    *,
    stray: bool,
    keep_occupancy: bool = False,
) -> tuple[list[dict], dict | None]:
    u = voter["printed_code"]
    book = stamp_book(style, u)
    marked = choose_marks(book, voter["catalog_name"], contests)
    vf = contests_vote_for(contests)
    event = None
    sheets = []
    dest.mkdir(parents=True, exist_ok=True)
    for face in book["faces"]:
        page = int(face.get("page") or 1)
        ballot_id = f"{u}/p{page}"
        occupancy = paint_png(face, marked)
        face_book = {
            "@type": "ZTE.BallotBook",
            "ballot_style_id": book.get("ballot_style_id"),
            "printed_code": u,
            "page_count": 1,
            "faces": [face],
        }
        if stray and page == 1:
            occupancy = scribble(occupancy)
            event = detect_stray(occupancy, face_book, u)
            if event is None:
                raise RuntimeError("expected stray ink on the poison sheet")
        abused, issues = abuse_scan(occupancy, seed=ballot_id)
        canon = canonicalize_then_strip(abused, face_book)
        path = dest / f"{ballot_id.replace('/', '-')}.png"
        scan_path = dest / f"{path.stem}.scan.png"
        scan_path.write_bytes(abused)
        path.write_bytes(canon)
        geo = geometry_for_face(face, vf)
        geo_path = dest / f"{path.stem}.geometry.json"
        geo_path.write_text(json.dumps(geo), encoding="utf-8")
        row = {
            "ballot_id": ballot_id,
            "voter_u": u,
            "precinct_id": voter["precinct_id"],
            "page": page,
            "png": str(path),
            "scan_png": str(scan_path),
            "scan_issues": issues,
            "geometry": str(geo_path),
            "face_book": face_book,
            "vote_for": geo["vote_for"],
            "wire": intended_wire(
                {"faces": [face]},
                ballot_id,
                marked,
            ),
        }
        if keep_occupancy:
            occ_path = dest / f"{path.stem}.occupancy.png"
            occ_path.write_bytes(occupancy)
            row["occupancy_png"] = str(occ_path)
        sheets.append(row)
    return sheets, event


def ensure_counter(name: str) -> Path:
    if name == "go":
        path, build, tool = GO_BIN, GO_BUILD, "go"
    elif name == "rust":
        path, build, tool = RUST_BIN, RUST_BUILD, "cargo"
    elif name == "cpp":
        path, build = CPP_BIN, CPP_BUILD
        tool = "clang++" if shutil.which("clang++") else "g++"
    else:
        raise ValueError(name)
    if path.is_file():
        return path
    if not shutil.which(tool):
        raise FileNotFoundError(f"{tool} toolchain missing for {name} counter")
    subprocess.run(["/bin/sh", str(build)], check=True, cwd=ROOT)
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def run_counter(binary: Path, sheet: dict) -> dict:
    proc = subprocess.run(
        [
            str(binary),
            "--png",
            sheet["png"],
            "--geometry",
            sheet["geometry"],
            "--ballot-id",
            sheet["ballot_id"],
            "--threshold",
            THRESHOLD,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(proc.stdout)


def mark_set(wire: dict) -> set[tuple[str, str]]:
    return {(m["option_id"], m["state"]) for m in wire.get("marks") or []}


def option_contest(books: dict[str, dict]) -> dict[str, str]:
    out: dict[str, str] = {}
    for book in books.values():
        for face in book.get("faces") or []:
            for r in face.get("selection_regions") or []:
                out[r["option_id"]] = r["contest_id"]
    return out


def all_vote_for(by_precinct_contests: dict[str, list]) -> dict[str, int]:
    out: dict[str, int] = {}
    for contests in by_precinct_contests.values():
        out.update(contests_vote_for(contests))
    return out


def run_election(
    out_dir: Path,
    *,
    limit: int = 8,
    people: list[dict] | None = None,
) -> dict[str, Any]:
    books = style_books()
    by_name = catalog_contests()
    contests_of = {
        p: [by_name[contest_by_name(parse_lane_county_proof(), n)["name"]] for n in names]
        for p, names in PRECINCT_STYLES.items()
    }
    voters = assign_roll(limit=limit, people=people)
    _progress(f"virtual election: {len(voters)} voters")
    sheets: list[dict] = []
    stray_event = None
    for i, voter in enumerate(voters):
        precinct = voter["precinct_id"]
        bunch, event = paint_sheets(
            voter,
            books[precinct],
            contests_of[precinct],
            out_dir / precinct,
            stray=(i == 0),
        )
        if event:
            stray_event = event
        sheets.extend(bunch)
        if (i + 1) % 50 == 0 or i + 1 == len(voters):
            _progress(f"painted {i + 1}/{len(voters)} voters ({len(sheets)} sheets)")

    go_bin = ensure_counter("go")
    rust_bin = ensure_counter("rust")
    go_shuf = virtual_shuffle(
        sheets,
        seed="virtual-go",
        counter_id="go",
        image_set_id=SET_ID,
        shuffled_at=STAMP,
    )
    rust_shuf = virtual_shuffle(
        sheets,
        seed="virtual-rust",
        counter_id="rust",
        image_set_id=SET_ID,
        shuffled_at=STAMP,
    )
    go_wires = []
    for i, s in enumerate(go_shuf["items"]):
        go_wires.append(run_counter(go_bin, s))
        if (i + 1) % 100 == 0 or i + 1 == len(go_shuf["items"]):
            _progress(f"go counted {i + 1}/{len(go_shuf['items'])}")
    rust_wires = []
    for i, s in enumerate(rust_shuf["items"]):
        rust_wires.append(run_counter(rust_bin, s))
        if (i + 1) % 100 == 0 or i + 1 == len(rust_shuf["items"]):
            _progress(f"rust counted {i + 1}/{len(rust_shuf['items'])}")

    by_go = {w["ballot_id"]: w for w in go_wires}
    by_rust = {w["ballot_id"]: w for w in rust_wires}
    mismatches = []
    for sheet in sheets:
        bid = sheet["ballot_id"]
        want = mark_set(sheet["wire"])
        g = mark_set(by_go[bid])
        r = mark_set(by_rust[bid])
        if g != want or r != want:
            mismatches.append({"ballot_id": bid, "want": sorted(want), "go": sorted(g), "rust": sorted(r)})

    oc = option_contest(books)
    vf = all_vote_for(contests_of)
    go_rep = counter_report(
        counter_id="go",
        image_set_id=SET_ID,
        wires=go_wires,
        option_contest=oc,
        generated_at=STAMP,
        vote_for=vf,
        completed_at=STAMP,
    )
    rust_rep = counter_report(
        counter_id="rust",
        image_set_id=SET_ID,
        wires=rust_wires,
        option_contest=oc,
        generated_at=STAMP,
        vote_for=vf,
        completed_at=STAMP,
    )
    err = occupancy_err(go_wires, oc, generated_at=STAMP, vote_for=vf)
    return {
        "voters": len(voters),
        "sheets": len(sheets),
        "stray": stray_event,
        "go_shuffle": go_shuf["record"],
        "rust_shuffle": rust_shuf["record"],
        "mismatches": mismatches,
        "go_report": go_rep["report"],
        "rust_report": rust_rep["report"],
        "err": err,
        "hashes_match": go_rep["report"]["contest_result_sha256"]
        == rust_rep["report"]["contest_result_sha256"],
        "orders_differ": go_shuf["record"]["order"] != rust_shuf["record"]["order"],
    }


def err_counts(err: dict) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for contest in err["Election"][0]["Contest"]:
        cid = contest["@id"]
        out[cid] = {
            s["@id"]: s["VoteCounts"][0]["Count"] for s in contest["ContestSelection"]
        }
    return out
