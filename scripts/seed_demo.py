"""Seed the live registration API so the demo gallery has real data.

Talks to http://127.0.0.1:8000. In-memory DuckDB is wiped on uvicorn restart.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "docs" / "demo" / "seed.json"


def _req(method: str, path: str, *, body=None, actor: str | None = None) -> dict | bytes | str:
    data = None
    headers = {}
    if actor:
        headers["X-ZTE-Actor-Key-Id"] = actor
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            ctype = r.headers.get_content_type()
            raw = r.read()
            if ctype == "application/json":
                return json.loads(raw.decode())
            if ctype == "image/png":
                return raw
            return raw.decode()
    except urllib.error.HTTPError as e:
        detail = e.read().decode()
        raise SystemExit(f"{method} {path} -> {e.code} {detail}") from e


def cmd(name: str, actor: str, body: dict) -> dict:
    return _req(
        "POST",
        f"/commands/{name}",
        actor=actor,
        body={
            "meta": {
                "@type": "ZTE.CommandMeta",
                "idempotency_key": str(uuid.uuid4()),
                "issued_at": "2026-12-16T03:00:00Z",
                "actor_key_id": actor,
            },
            "body": body,
        },
    )


def query(name: str, actor: str | None = None, **params) -> dict:
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    path = f"/queries/{name}" + (f"?{q}" if q else "")
    return _req("GET", path, actor=actor)


def register(given: str, family: str, precinct: str = "p1") -> str:
    r = cmd(
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": given,
            "family_name": family,
            "precinct_id": precinct,
        },
    )
    pid = r["proposal_id"]
    cmd("EndorsePending", "party-a", {"proposal_id": pid})
    done = cmd("EndorsePending", "party-b", {"proposal_id": pid})
    assert done["status"] == "accepted", done
    return done["voter_id"]


def define(name: str, body: dict) -> dict:
    r = cmd(name, "gov", body)
    assert r["status"] == "accepted", r
    return r


def main() -> None:
    health = _req("GET", "/health")
    if not health.get("ok"):
        raise SystemExit(health)

    ada = register("Ada", "Lovelace")
    hopper_body = {
        "@type": "ZTE.RegisterVoter",
        "given_name": "Grace",
        "family_name": "Hopper",
        "precinct_id": "p1",
        "Voter": {
            "@type": "VRI.Voter",
            "Name": {
                "@type": "VRI.Name",
                "FirstName": "Grace",
                "LastName": "Hopper",
            },
            "ResidenceAddress": {
                "@type": "addr.NumberedThoroughfareAddress_type",
                "CompleteAddressNumber": "1",
                "CompleteStreetName": "Navy Yard",
                "CompletePlaceName1": "Arlington",
                "StateName": "VA",
                "ZipCode": "22202",
            },
            "DateOfBirth": "1906-12-09",
        },
        "VoterStatus": "active",
        "HavaIdRequired": False,
    }
    hopper_r = cmd("RegisterVoter", "gov", hopper_body)
    hopper_pid = hopper_r["proposal_id"]
    cmd("EndorsePending", "party-a", {"proposal_id": hopper_pid})
    hopper_done = cmd("EndorsePending", "party-b", {"proposal_id": hopper_pid})
    hopper = hopper_done["voter_id"]
    turing = register("Alan", "Turing")
    babbage = register("Charles", "Babbage")

    sd = cmd("SoftDeleteVoter", "gov", {"record_id": babbage, "reason": "moved"})
    cmd("EndorsePending", "party-a", {"proposal_id": sd["proposal_id"]})
    gone = cmd("EndorsePending", "civic", {"proposal_id": sd["proposal_id"]})
    assert gone["status"] == "accepted", gone

    pending = cmd(
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Hedy",
            "family_name": "Lamarr",
            "precinct_id": "p1",
        },
    )

    mayor = define(
        "DefineContest",
        {
            "name": "Mayor",
            "kind": "candidate_office",
            "vote_for": 1,
            "VoteVariation": "n-of-m",
            "VotesAllowed": 1,
            "NumberElected": 1,
            "write_in": True,
            "keep_together": True,
            "group_label": "city",
        },
    )["contest_id"]
    define(
        "DefineOption",
        {
            "contest_id": mayor,
            "name": "Dan Sullivan",
            "party_id": "a",
            "sequence": ["🐴", "🍎"],
        },
    )
    define(
        "DefineOption",
        {
            "contest_id": mayor,
            "name": "Ada Lovelace",
            "party_id": "b",
            "sequence": ["🐘", "⚽"],
        },
    )

    parks = define(
        "DefineContest",
        {
            "name": "Shall the city keep the parks in trust?",
            "kind": "proposition",
            "vote_for": 1,
            "keep_together": True,
            "group_label": "city",
            "divider_after": True,
        },
    )["contest_id"]
    define(
        "DefineOption",
        {
            "contest_id": parks,
            "name": "Yes",
            "party_id": "measure",
            "sequence": ["🔑", "🎯"],
        },
    )
    define(
        "DefineOption",
        {
            "contest_id": parks,
            "name": "No",
            "party_id": "measure",
            "sequence": ["🔑", "🚗"],
        },
    )

    define("AssignStyleContest", {"precinct_id": "p1", "contest_id": mayor})
    define("AssignStyleContest", {"precinct_id": "p1", "contest_id": parks})

    pub = define(
        "PublishBallotDefinition",
        {
            "precinct_id": "p1",
            "BallotFormat": {
                "@type": "BallotDefinition.BallotFormat",
                "ShortEdge": 8.5,
                "LongEdge": 11,
                "MeasurementUnit": "in",
                "Orientation": "portrait",
                "SelectionCaptureMethod": "omr",
                "Application": "ZTE",
            },
        },
    )
    issued = define("IssueBallotSheet", {"precinct_id": "p1"})
    cutoff = cmd("PublishRollCutoff", "gov", {"cutoff_at": "2026-12-16T00:00:00Z"})

    shots = Path(__file__).resolve().parents[1] / "docs" / "demo" / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    png = _req(
        "GET",
        "/preview/ballot.png?"
        + urllib.parse.urlencode(
            {"printed_code": issued["printed_code"], "precinct_id": "p1"}
        ),
        actor="gov",
    )
    assert isinstance(png, (bytes, bytearray))
    (shots / "ballot-sheet.png").write_bytes(png)

    yml = _req(
        "GET",
        "/export/ballot-definition.yaml?precinct_id=p1",
        actor="gov",
    )
    (shots / "ballot-definition.yaml").write_text(
        yml if isinstance(yml, str) else yml.decode(), encoding="utf-8"
    )

    seed = {
        "ada": ada,
        "hopper": hopper,
        "turing": turing,
        "babbage_soft_deleted": babbage,
        "pending_proposal_id": pending["proposal_id"],
        "mayor_id": mayor,
        "parks_id": parks,
        "definition_id": pub["definition_id"],
        "printed_code": issued["printed_code"],
        "issue_id": issued["issue_id"],
        "payloads": issued["payloads"],
        "cutoff": cutoff,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(seed, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(seed, indent=2))


if __name__ == "__main__":
    sys.exit(main())
