"""Build Lane County styles, comic-book voters, and letter-page stills.

Uses the vendored E-019 catalog and IRS 990 address fixture. Demo oracles:
Villain middle names are felons; PO: colocators are not residences.
"""

from __future__ import annotations

import json
import sys
from io import BytesIO
from pathlib import Path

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
from irs990_addresses import load_lane_addresses, residence_address  # noqa: E402
from lane_county_proof import (  # noqa: E402
    PRECINCT_STYLES,
    contest_by_name,
    parse_lane_county_proof,
    stamp_designer_fields,
)

SHOTS = ROOT / "docs" / "demo" / "shots"
SEED = ROOT / "docs" / "demo" / "seed-lane.json"


def _commit_contests(client: TestClient, contests: list[dict]) -> dict[str, str]:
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
        if c.get("jurisdiction"):
            body["group"] = c["jurisdiction"]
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
    pid = r.json()["proposal_id"]
    cmd(client, "EndorsePending", "party-a", {"proposal_id": pid})
    done = cmd(client, "EndorsePending", "party-b", {"proposal_id": pid})
    assert done.json()["status"] == "accepted", done.text
    return done.json()["voter_id"]


def _pair_roll() -> list[tuple[dict, dict]]:
    addrs = load_lane_addresses()
    people = comic_roll()
    villains = [p for p in people if p["middle_name"] == "Villain"]
    heroes = [p for p in people if p["middle_name"] == "Hero"]
    po = [a for a in addrs if a["colocator_kind"] == "po"]
    ll = [a for a in addrs if a["colocator_kind"] == "ll"]
    pairs: list[tuple[dict, dict]] = []
    vi = hi = 0
    for i, addr in enumerate(po):
        if i % 2 == 0:
            pairs.append((villains[vi], addr))
            vi += 1
        else:
            pairs.append((heroes[hi], addr))
            hi += 1
    for i, addr in enumerate(ll):
        if i < 4:
            pairs.append((villains[vi], addr))
            vi += 1
        else:
            pairs.append((heroes[hi], addr))
            hi += 1
    return pairs


def _write_web(png: bytes, dest: Path) -> None:
    im = Image.open(BytesIO(png))
    w, h = im.size
    web = im.resize((900, max(1, int(h * 900 / w))), Image.Resampling.LANCZOS)
    web.save(dest, format="PNG")


def main() -> int:
    client = TestClient(create_app(":memory:", oracle_driver=demo_oracles()))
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
        commit_cmd(client, "PublishBallotDefinition", {"precinct_id": precinct})

    SHOTS.mkdir(parents=True, exist_ok=True)
    pages = {}
    headers = {"X-ZTE-Actor-Key-Id": "gov"}
    for precinct in PRECINCT_STYLES:
        printed = f"U-{precinct.upper()}"
        png = client.get(
            "/preview/ballot.png",
            params={"printed_code": printed, "precinct_id": precinct},
            headers=headers,
        )
        assert png.status_code == 200, png.text[:300]
        full = SHOTS / f"{precinct}.png"
        web = SHOTS / f"{precinct}-web.png"
        full.write_bytes(png.content)
        _write_web(png.content, web)
        preview = client.get(
            "/queries/BallotFacePreview",
            params={"printed_code": printed, "precinct_id": precinct},
            headers=headers,
        ).json()["body"]
        pages[precinct] = {
            "printed_code": printed,
            "page_count": preview["page_count"],
            "png": str(full.relative_to(ROOT)),
        }

    roll = []
    for person, addr in _pair_roll():
        vid = _register(client, person, addr)
        el = client.get(
            "/queries/Eligibility",
            params={"id": vid},
            headers=headers,
        ).json()["body"]
        roll.append(
            {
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
        )

    seed = {
        "contests": ids,
        "pages": pages,
        "voters": len(roll),
        "eligible": sum(1 for r in roll if r["eligible"]),
        "felon": sum(1 for r in roll if r.get("reason") == "felon"),
        "po_box": sum(1 for r in roll if r.get("reason") == "po-box-residence"),
        "roll": roll,
    }
    SEED.write_text(json.dumps(seed, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: seed[k] for k in ("voters", "eligible", "felon", "po_box", "pages")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
