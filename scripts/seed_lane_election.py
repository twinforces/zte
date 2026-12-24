"""Build Lane County styles, comic-book voters, and letter-page stills.

Uses the vendored E-019 catalog and IRS 990 address fixture. Demo oracles:
Villain middle names are felons; PO: colocators are not residences.
"""

from __future__ import annotations

import argparse
import json
import sys
from io import BytesIO
from pathlib import Path

import httpx
from PIL import Image
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
for p in (
    ROOT / "services" / "registration",
    ROOT / "services" / "ballot-production",
    ROOT / "services" / "oracle",
    ROOT / "tests" / "harness",
):
    sys.path.insert(0, str(p))

from app import create_app  # noqa: E402
from comic_voters import comic_person, comic_roll, vri_name  # noqa: E402
from demo_oracles import demo_oracles  # noqa: E402
from http_helpers import cmd, commit_cmd  # noqa: E402
from irs990_addresses import load_comic_addresses, residence_address  # noqa: E402
from lane_county_proof import (  # noqa: E402
    PRECINCT_STYLES,
    contest_by_name,
    parse_lane_county_proof,
    stamp_designer_fields,
)

SHOTS = ROOT / "docs" / "demo" / "shots"
SEED = ROOT / "docs" / "demo" / "seed-lane.json"
LIVE = "http://127.0.0.1:8000"
BALLOT_WHY = "Creating ballot for testing"
ROLL_WHY = "Updating voter info for testing"


class LiveResponse:
    def __init__(self, r: httpx.Response) -> None:
        self.status_code = r.status_code
        self.content = r.content
        self.text = r.text
        self._r = r

    def json(self) -> object:
        return self._r.json()


class LiveClient:
    """Enough of TestClient for cmd / GET preview against a live uvicorn."""

    def __init__(self, base: str = LIVE) -> None:
        self._c = httpx.Client(base_url=base, timeout=120.0)

    def post(self, path: str, json: dict | None = None, headers: dict | None = None):
        return LiveResponse(self._c.post(path, json=json, headers=headers))

    def get(self, path: str, params: dict | None = None, headers: dict | None = None):
        return LiveResponse(self._c.get(path, params=params, headers=headers))


def _commit_contests(client, contests: list[dict]) -> dict[str, str]:
    ids: dict[str, str] = {}
    for c in stamp_designer_fields(contests):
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
        cid = commit_cmd(client, "DefineContest", body, why=BALLOT_WHY)["contest_id"]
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
                why=BALLOT_WHY,
            )
    return ids


def _assign(client, precinct: str, ids: dict[str, str], names: list[str]) -> None:
    for name in names:
        commit_cmd(
            client,
            "AssignStyleContest",
            {"precinct_id": precinct, "contest_id": ids[name]},
            why=BALLOT_WHY,
        )


def _register(client, person: dict, addr: dict) -> str:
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
    r = cmd(client, "RegisterVoter", "gov", body, why=ROLL_WHY)
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid}, why=ROLL_WHY)
    done = cmd(client, "EndorsePending", "party-b", {"proposal_id": pid}, why=ROLL_WHY)
    assert done.json()["status"] == "accepted", done.text
    return done.json()["voter_id"]


def _pair_roll() -> list[tuple[dict, dict]]:
    people = comic_roll()
    addrs = load_comic_addresses()
    if len(addrs) != len(people):
        raise SystemExit(
            f"address fixture has {len(addrs)} rows, comic roll has {len(people)}"
        )
    precincts = list(PRECINCT_STYLES)
    pairs: list[tuple[dict, dict]] = []
    for i, (person, addr) in enumerate(zip(people, addrs)):
        row = {**addr, "precinct_id": precincts[i % len(precincts)]}
        pairs.append((person, row))
    return pairs


def _write_web(png: bytes, dest: Path) -> None:
    im = Image.open(BytesIO(png))
    w, h = im.size
    web = im.resize((900, max(1, int(h * 900 / w))), Image.Resampling.LANCZOS)
    web.save(dest, format="PNG")


def _register_pending(client, person: dict, addr: dict) -> str:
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
    r = cmd(client, "RegisterVoter", "gov", body, why=ROLL_WHY)
    assert r.status_code == 200, r.text
    return r.json()["proposal_id"]


def _client(live: bool):
    if live:
        c = LiveClient()
        health = c.get("/health")
        if health.status_code != 200 or not (health.json() or {}).get("ok"):
            raise SystemExit(f"live API not up: {health.status_code} {health.text[:200]}")
        return c
    return TestClient(create_app(":memory:", oracle_driver=demo_oracles()))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live",
        action="store_true",
        help="Seed http://127.0.0.1:8000 (ZTE_ORACLE=demo DuckDB) instead of an in-process app",
    )
    args = parser.parse_args()
    client = _client(args.live)
    catalog = parse_lane_county_proof()
    needles = []
    for names in PRECINCT_STYLES.values():
        needles.extend(names)
    unique = list(dict.fromkeys(needles))
    contests = [contest_by_name(catalog, n) for n in unique]
    ids = _commit_contests(client, contests)
    for precinct, names in PRECINCT_STYLES.items():
        _assign(
            client,
            precinct,
            ids,
            [contest_by_name(catalog, n)["name"] for n in names],
        )
        commit_cmd(
            client, "PublishBallotDefinition", {"precinct_id": precinct}, why=BALLOT_WHY
        )

    SHOTS.mkdir(parents=True, exist_ok=True)
    pages = {}
    headers = {"X-ZTE-Actor-Key-Id": "gov"}
    for precinct in PRECINCT_STYLES:
        printed = f"U-{precinct.upper()}"
        preview = client.get(
            "/queries/BallotFacePreview",
            params={"printed_code": printed, "precinct_id": precinct},
            headers=headers,
        ).json()["body"]
        files = []
        for n in range(1, int(preview["page_count"]) + 1):
            png = client.get(
                "/preview/ballot.png",
                params={
                    "printed_code": printed,
                    "precinct_id": precinct,
                    "page": n,
                },
                headers=headers,
            )
            assert png.status_code == 200, png.text[:300]
            full = SHOTS / f"{precinct}-p{n}.png"
            web = SHOTS / f"{precinct}-p{n}-web.png"
            full.write_bytes(png.content)
            _write_web(png.content, web)
            files.append(str(full.relative_to(ROOT)))
        pages[precinct] = {
            "printed_code": printed,
            "page_count": preview["page_count"],
            "png": files,
        }

    roll = []
    lookup = {}
    pairs = _pair_roll()
    pending_proposal_id = None
    pending_name = None
    for i, (person, addr) in enumerate(pairs):
        last = i == len(pairs) - 1
        if last:
            pending_proposal_id = _register_pending(client, person, addr)
            pending_name = vri_name(person)["FullName"]
            continue
        vid = _register(client, person, addr)
        el = client.get(
            "/queries/Eligibility",
            params={"id": vid},
            headers=headers,
        ).json()["body"]
        row = {
            "voter_id": vid,
            "full_name": vri_name(person)["FullName"],
            "alignment": person["alignment"],
            "precinct_id": addr["precinct_id"],
            "colocator_kind": addr["colocator_kind"],
            "eligible": el.get("eligible"),
            "reason": el.get("OtherReason")
            or (
                (el.get("VoterClassification") or [{}])[0].get("Type")
                if not el.get("eligible")
                else None
            ),
        }
        roll.append(row)
        lookup[row["full_name"]] = vid

    seed = {
        "contests": ids,
        "pages": pages,
        "voters": len(roll),
        "eligible": sum(1 for r in roll if r["eligible"]),
        "felon": sum(1 for r in roll if r.get("reason") == "felon"),
        "po_box": sum(1 for r in roll if r.get("reason") == "po-box-residence"),
        "pending_proposal_id": pending_proposal_id,
        "pending_name": pending_name,
        "lookup": {
            "iron_man": lookup.get("Iron Hero Man"),
            "doctor_doom": lookup.get("Doctor Villain Doom"),
        },
        "roll": roll,
    }
    SEED.write_text(json.dumps(seed, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                k: seed[k]
                for k in (
                    "voters",
                    "eligible",
                    "felon",
                    "po_box",
                    "pending_proposal_id",
                    "pending_name",
                    "lookup",
                    "pages",
                )
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
