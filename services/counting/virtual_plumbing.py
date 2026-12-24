"""Virtual Lane election through CQRS: register, check in, dual-commit, count.

Occupancy-only `run_election` skips the door. This path posts RegisterVoter
with demo oracles, issues U only to eligible people, pretends two cameras,
then records shuffle and C++/Go/Rust occupancy on the counting host.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from comic_voters import comic_roll, vri_name
from fabric_ledger import FabricLedgerDriver
from demo_oracles import demo_oracles
from http_helpers import cmd, commit_cmd
from irs990_addresses import load_comic_addresses, residence_address
from lane_county_proof import PRECINCT_STYLES, contest_by_name, parse_lane_county_proof, stamp_designer_fields
from nist_out import counter_report, occupancy_err
from orient import canonicalize_png
from scan_issues import abuse_scan
from virtual_election import (
    STAMP,
    THRESHOLD,
    _progress,
    catalog_contests,
    ensure_counter,
    err_counts,
    mark_set,
    option_contest,
    paint_sheets,
    run_counter,
    style_books,
)

ROOT = Path(__file__).resolve().parents[2]
REG_APP = ROOT / "services" / "registration" / "app.py"
CAP_APP = ROOT / "services" / "capture" / "app.py"
CNT_APP = ROOT / "services" / "counting" / "app.py"
PLUMBING_SET = "virtual-lane-plumbing"
UNUSED_STOCK = 7
GOV = {"X-ZTE-Actor-Key-Id": "gov"}
FABRIC_GW = os.environ.get("ZTE_FABRIC_GATEWAY", "http://127.0.0.1:7474")


class VirtualElectionFabric(FabricLedgerDriver):
    """Append this run's facts. Do not rebuild leftover lab cutoff into DuckDB."""

    def list_facts(self) -> list:
        return []


def probe_fabric(url: str) -> int:
    return len(FabricLedgerDriver(url).list_facts())


def _load_create_app(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod.create_app


def _eligibility_reason(body: dict) -> str | None:
    if body.get("eligible"):
        return None
    return body.get("OtherReason") or (
        (body.get("VoterClassification") or [{}])[0].get("Type")
    )


def _commit_contests(reg: TestClient) -> dict[str, str]:
    catalog = parse_lane_county_proof()
    needles: list[str] = []
    for names in PRECINCT_STYLES.values():
        needles.extend(names)
    unique = list(dict.fromkeys(needles))
    contests = stamp_designer_fields([contest_by_name(catalog, n) for n in unique])
    ids: dict[str, str] = {}
    for c in contests:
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
        if c.get("column_break"):
            body["column_break"] = True
        cid = commit_cmd(reg, "DefineContest", body)["contest_id"]
        ids[c["name"]] = cid
        for opt in c["options"]:
            commit_cmd(
                reg,
                "DefineOption",
                {
                    "contest_id": cid,
                    "name": opt["name"],
                    "party_id": opt["party_id"],
                    "sequence": opt["sequence"],
                    "party": opt.get("party"),
                },
            )
    for precinct, names in PRECINCT_STYLES.items():
        for n in names:
            commit_cmd(
                reg,
                "AssignStyleContest",
                {
                    "precinct_id": precinct,
                    "contest_id": ids[contest_by_name(catalog, n)["name"]],
                },
            )
        commit_cmd(reg, "PublishBallotDefinition", {"precinct_id": precinct})
    return ids


def _register(reg: TestClient, person: dict, addr: dict) -> str:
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
    r = cmd(reg, "RegisterVoter", "gov", body)
    pid = r.json()["proposal_id"]
    cmd(reg, "EndorsePending", "party-a", {"proposal_id": pid})
    done = cmd(reg, "EndorsePending", "party-b", {"proposal_id": pid})
    if done.json().get("status") != "accepted":
        raise RuntimeError(done.text)
    return done.json()["voter_id"]


def _register_pending(reg: TestClient, person: dict, addr: dict) -> str:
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
    r = cmd(reg, "RegisterVoter", "gov", body)
    if r.status_code != 200:
        raise RuntimeError(r.text)
    return r.json()["proposal_id"]


def _pair_roll(*, limit: int | None, people: list[dict] | None) -> list[tuple[dict, dict]]:
    roll = people if people is not None else comic_roll()
    if limit is not None and limit > 0:
        roll = roll[:limit]
    addrs = load_comic_addresses()
    precincts = list(PRECINCT_STYLES)
    pairs: list[tuple[dict, dict]] = []
    for i, person in enumerate(roll):
        addr = {**addrs[i], "precinct_id": precincts[i % len(precincts)]}
        pairs.append((person, addr))
    return pairs


def _cap_cmd(cap: TestClient, name: str, body: dict):
    return cap.post(f"/commands/{name}", json={"body": body})


def _put_png(cap: TestClient, png: bytes) -> str:
    r = cap.put("/objects", content=png, headers={"Content-Type": "image/png"})
    if r.status_code != 200:
        raise RuntimeError(r.text)
    return r.json()["png_sha256"]


def _dual_commit(cap: TestClient, sheet: dict) -> dict:
    occupancy = Path(sheet["occupancy_png"]).read_bytes()
    book = sheet["face_book"]
    a, _ = abuse_scan(occupancy, seed=f"{sheet['ballot_id']}:a")
    b, _ = abuse_scan(occupancy, seed=f"{sheet['ballot_id']}:b")
    canon_a = canonicalize_png(a, book)
    canon_b = canonicalize_png(b, book)
    sha_a = _put_png(cap, canon_a)
    sha_b = _put_png(cap, canon_b)
    r = _cap_cmd(
        cap,
        "CommitImagePair",
        {
            "png_sha256_a": sha_a,
            "png_sha256_b": sha_b,
            "book": book,
            "vote_for": sheet.get("vote_for") or {},
            "pair_id": sheet["voter_u"],
            "knobs": {"mark_fill_threshold": float(THRESHOLD)},
        },
    )
    if r.status_code != 200:
        raise RuntimeError(r.text)
    out = r.json()
    cleaned = (out.get("substitution") or {}).get("cleaned_png_sha256")
    if cleaned:
        Path(sheet["png"]).write_bytes(cap.app.state.store.get(cleaned))
    return out


def run_plumbing(
    out_dir: Path,
    *,
    limit: int = 8,
    people: list[dict] | None = None,
    fabric: bool = False,
) -> dict[str, Any]:
    create_reg = _load_create_app(REG_APP, "zte_virtual_reg")
    create_cap = _load_create_app(CAP_APP, "zte_virtual_cap")
    create_cnt = _load_create_app(CNT_APP, "zte_virtual_cnt")
    fabric_info: dict[str, Any] = {"used": False, "gateway": None, "peer_facts": 0}
    extra: dict[str, Any] = {}
    if fabric:
        try:
            n = probe_fabric(FABRIC_GW)
        except Exception as e:
            raise RuntimeError(
                f"Fabric gateway not usable at {FABRIC_GW}: {e}. "
                "Start ./infra/fabric/native/up.sh or pass --no-fabric."
            ) from e
        extra["fabric_driver"] = VirtualElectionFabric(FABRIC_GW)
        fabric_info = {
            "used": True,
            "gateway": FABRIC_GW,
            "peer_facts": n,
            "rebuild": False,
            "note": "native lab is one orderer and one peer; DuckDB working set is this run",
        }
        _progress(f"virtual plumbing: Fabric {FABRIC_GW} ({n} facts already on the peer)")
    reg = TestClient(create_reg(":memory:", oracle_driver=demo_oracles(), **extra))
    cap = TestClient(create_cap())
    counting = TestClient(create_cnt())
    contest_ids = _commit_contests(reg)
    pairs = _pair_roll(limit=limit, people=people)
    books = style_books()
    by_name = catalog_contests()
    proof = parse_lane_county_proof()
    contests_of = {
        p: [by_name[contest_by_name(proof, n)["name"]] for n in names]
        for p, names in PRECINCT_STYLES.items()
    }

    accepted: list[dict] = []
    pending_proposal_id = None
    pending_name = None
    _progress(f"virtual plumbing: {len(pairs)} people")
    for i, (person, addr) in enumerate(pairs):
        last = i == len(pairs) - 1
        if last:
            pending_proposal_id = _register_pending(reg, person, addr)
            pending_name = vri_name(person)["FullName"]
            continue
        vid = _register(reg, person, addr)
        el = reg.get("/queries/Eligibility", params={"id": vid}, headers=GOV).json()["body"]
        accepted.append(
            {
                **person,
                "voter_id": vid,
                "precinct_id": addr["precinct_id"],
                "printed_code": f"aaaaaaaa-bbbb-4ccc-8ddd-{i:012d}",
                "eligible": bool(el.get("eligible")),
                "reason": _eligibility_reason(el),
            }
        )

    eligible = [v for v in accepted if v["eligible"]]
    denied = [v for v in accepted if not v["eligible"]]
    if not eligible:
        raise RuntimeError("need at least one eligible voter to check in")
    walkaway = eligible[-1]
    voters = eligible[:-1]
    if not voters:
        raise RuntimeError("need one eligible voter to issue a ballot plus one walkaway")

    for v in voters:
        r = _cap_cmd(cap, "RecordCheckIn", {"person_id": v["voter_id"]})
        if r.status_code != 200:
            raise RuntimeError(r.text)
        r = _cap_cmd(
            cap,
            "RecordBallotIssued",
            {"person_id": v["voter_id"], "printed_code": v["printed_code"]},
        )
        if r.status_code != 200:
            raise RuntimeError(r.text)
    r = _cap_cmd(cap, "RecordCheckIn", {"person_id": walkaway["voter_id"]})
    if r.status_code != 200:
        raise RuntimeError(r.text)
    r = _cap_cmd(cap, "RecordWalkaway", {"person_id": walkaway["voter_id"]})
    if r.status_code != 200:
        raise RuntimeError(r.text)

    sheets: list[dict] = []
    stray_event = None
    stray_commits = 0
    for i, voter in enumerate(voters):
        bunch, event = paint_sheets(
            voter,
            books[voter["precinct_id"]],
            contests_of[voter["precinct_id"]],
            out_dir / voter["precinct_id"],
            stray=(i == 0),
            keep_occupancy=True,
        )
        if event:
            stray_event = event
        for sheet in bunch:
            commit = _dual_commit(cap, sheet)
            if commit.get("stray_marks"):
                stray_commits += 1
            sheets.append(sheet)
        if (i + 1) % 20 == 0 or i + 1 == len(voters):
            _progress(f"issued {i + 1}/{len(voters)} ({len(sheets)} sheets)")

    unused = _cap_cmd(cap, "RecordUnusedStock", {"count": UNUSED_STOCK})
    if unused.status_code != 200:
        raise RuntimeError(unused.text)
    published = _cap_cmd(cap, "PublishImages", {"image_set_id": PLUMBING_SET})
    if published.status_code != 200:
        raise RuntimeError(published.text)
    close = cap.get("/queries/PrecinctClose").json()["body"]
    pending = reg.get("/queries/ListPendingProposals", headers=GOV).json()["body"]

    bins = {
        "cpp": ensure_counter("cpp"),
        "go": ensure_counter("go"),
        "rust": ensure_counter("rust"),
    }
    shuffles = {}
    reports = {}
    wires_by = {}
    oc = option_contest(books)
    vf = {}
    for contests in contests_of.values():
        for c in contests:
            vf[c["id"]] = int(c.get("vote_for") or 1)
    for cid, binary in bins.items():
        shuf = counting.post(
            "/commands/RecordVirtualShuffle",
            json={
                "body": {
                    "seed": f"virtual-{cid}",
                    "counter_id": cid,
                    "image_set_id": PLUMBING_SET,
                    "shuffled_at": STAMP,
                    "items": sheets,
                }
            },
        )
        if shuf.status_code != 200:
            raise RuntimeError(shuf.text)
        shuffles[cid] = shuf.json()["body"]
        ordered = shuf.json()["items"]
        wires = []
        for i, s in enumerate(ordered):
            wires.append(run_counter(binary, s))
            if (i + 1) % 50 == 0 or i + 1 == len(ordered):
                _progress(f"{cid} counted {i + 1}/{len(ordered)}")
        wires_by[cid] = wires
        rec = counting.post(
            "/commands/RecordCounterReport",
            json={
                "body": {
                    "counter_id": cid,
                    "image_set_id": PLUMBING_SET,
                    "wires": wires,
                }
            },
        )
        reports[cid] = {"status_code": rec.status_code, "body": rec.json()}
        if rec.status_code != 200:
            raise RuntimeError(rec.text)

    agreement = counting.get(
        "/queries/CounterAgreement", params={"id": PLUMBING_SET}
    ).json()
    go_rep = counter_report(
        counter_id="go",
        image_set_id=PLUMBING_SET,
        wires=wires_by["go"],
        option_contest=oc,
        generated_at=STAMP,
        vote_for=vf,
        completed_at=STAMP,
    )
    rust_rep = counter_report(
        counter_id="rust",
        image_set_id=PLUMBING_SET,
        wires=wires_by["rust"],
        option_contest=oc,
        generated_at=STAMP,
        vote_for=vf,
        completed_at=STAMP,
    )
    cpp_rep = counter_report(
        counter_id="cpp",
        image_set_id=PLUMBING_SET,
        wires=wires_by["cpp"],
        option_contest=oc,
        generated_at=STAMP,
        vote_for=vf,
        completed_at=STAMP,
    )
    mismatches = []
    by_go = {w["ballot_id"]: w for w in wires_by["go"]}
    by_rust = {w["ballot_id"]: w for w in wires_by["rust"]}
    by_cpp = {w["ballot_id"]: w for w in wires_by["cpp"]}
    for sheet in sheets:
        bid = sheet["ballot_id"]
        g, rs, c = mark_set(by_go[bid]), mark_set(by_rust[bid]), mark_set(by_cpp[bid])
        if g != rs or g != c:
            mismatches.append(bid)
    err = occupancy_err(wires_by["go"], oc, generated_at=STAMP, vote_for=vf)
    return {
        "contest_ids": contest_ids,
        "registered": len(accepted),
        "pending_proposal_id": pending_proposal_id,
        "pending_name": pending_name,
        "pending_count": len((pending or {}).get("proposals") or []),
        "eligible": len(eligible),
        "denied": [
            {"voter_id": v["voter_id"], "reason": v["reason"], "name": vri_name(v)["FullName"]}
            for v in denied
        ],
        "checked_in": close["people"]["checked_in"],
        "walkaway": close["people"]["walkaway"],
        "successful_votes": close["people"]["successful_votes"],
        "issued": close["sheets"]["supplied"],
        "people_balanced": close["people"]["balanced"],
        "sheets_balanced": close["sheets"]["balanced"],
        "close": close,
        "sheets": len(sheets),
        "stray": stray_event,
        "stray_commits": stray_commits,
        "published": published.json().get("body", {}).get("@type"),
        "shuffles": {k: v.get("order_sha256") for k, v in shuffles.items()},
        "orders_differ": shuffles["go"]["order"] != shuffles["rust"]["order"],
        "agreement": (agreement.get("body") or agreement).get("status"),
        "mismatches": mismatches,
        "hashes_match": go_rep["report"]["contest_result_sha256"]
        == rust_rep["report"]["contest_result_sha256"]
        == cpp_rep["report"]["contest_result_sha256"],
        "go_report": go_rep["report"],
        "rust_report": rust_rep["report"],
        "cpp_report": cpp_rep["report"],
        "err": err,
        "tally": err_counts(err),
        "image_set_id": PLUMBING_SET,
        "fabric": fabric_info,
    }
