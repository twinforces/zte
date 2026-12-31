"""Go/Rust voter-list CQRS HTTP. Python is tests only."""

from __future__ import annotations

import hashlib
import uuid

import httpx
import pytest

from native_cqrs import ROOT, need_bin, spawn

BINS = {
    "go": (
        ROOT / "services" / "registration" / "http-go" / "build" / "zte-registration-go",
        ROOT / "services" / "registration" / "http-go" / "build.sh",
        "go",
    ),
    "rust": (
        ROOT / "services" / "registration" / "http-rust" / "target" / "release" / "zte-registration-rust",
        ROOT / "services" / "registration" / "http-rust" / "build.sh",
        "cargo",
    ),
}


@pytest.fixture(params=["go", "rust"])
def reg(request):
    path, build, tool = BINS[request.param]
    binary = need_bin(path, build, tool)
    yield from spawn(binary)


def _cmd(base: str, name: str, actor: str, body: dict) -> httpx.Response:
    return httpx.post(
        f"{base}/commands/{name}",
        json={
            "meta": {
                "@type": "ZTE.CommandMeta",
                "idempotency_key": str(uuid.uuid4()),
                "issued_at": "2026-12-15T20:00:00Z",
                "actor_key_id": actor,
            },
            "body": body,
        },
        timeout=5,
    )


def _commit(base: str, given: str, family: str, precinct: str = "p1") -> str:
    r = _cmd(
        base,
        "RegisterVoter",
        "gov",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": given,
            "family_name": family,
            "precinct_id": precinct,
        },
    )
    assert r.status_code == 200, r.text
    pid = r.json()["proposal_id"]
    assert r.json()["status"] == "pending"
    r2 = _cmd(base, "EndorsePending", "party-a", {"proposal_id": pid})
    assert r2.json()["status"] == "pending"
    r3 = _cmd(base, "EndorsePending", "party-b", {"proposal_id": pid})
    assert r3.status_code == 200, r3.text
    assert r3.json()["status"] == "accepted"
    return r3.json()["voter_id"]


def test_system_identification_is_public(reg: str) -> None:
    r = httpx.get(f"{reg}/queries/SystemIdentification", timeout=5)
    assert r.status_code == 200
    assert r.headers.get("cache-control") == "no-store"
    body = r.json()["body"]
    assert body["@type"] == "ZTE.SystemIdentification"
    assert body["product"] == "ZTE"
    assert body["service"] == "registration"
    assert body["runtime"] in ("go", "rust")
    assert body["fabric_version"] is None
    assert [c["name"] for c in body["counters"]] == [
        "zte-counter-cpp",
        "zte-counter-go",
        "zte-counter-rust",
    ]
    for c in body["counters"]:
        src = c.get("source_sha256")
        assert src is None or (isinstance(src, str) and len(src) == 64)
        binary = c.get("binary_sha256")
        assert binary is None or (isinstance(binary, str) and len(binary) == 64)
        assert c.get("language") in ("C++", "Go", "Rust")
    assert any(c.get("source_sha256") for c in body["counters"])
    assert body["style_hashes"] == []


def test_signed_hash_is_public(reg: str) -> None:
    r = httpx.get(f"{reg}/queries/SignedHashValidation", timeout=5)
    assert r.status_code == 200
    assert r.headers.get("cache-control") == "no-store"
    body = r.json()["body"]
    assert body["@type"] == "ZTE.SignedHashValidation"
    assert body["standard"] == "VVSG 2.0 TA3.2-E"
    assert len(body["report_sha256"]) == 64
    assert [c["name"] for c in body["components"]] == [
        "zte-counter-cpp",
        "zte-counter-go",
        "zte-counter-rust",
    ]
    missing = [c["name"] for c in body["components"] if not c.get("binary_sha256")]
    assert body["dont_know_binaries"] == missing


def test_health_xml_hard_delete(reg: str) -> None:
    h = httpx.get(f"{reg}/health", timeout=5).json()
    assert h["ok"] is True
    assert h["service"] == "registration"
    assert h["runtime"] in ("go", "rust")
    bad = _cmd(reg, "HardDeleteVoter", "gov", {"record_id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = httpx.post(
        f"{reg}/commands/RegisterVoter",
        content=b"<roll/>",
        headers={"Content-Type": "application/xml"},
        timeout=5,
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"


def test_three_of_five_and_ack(reg: str) -> None:
    vid = _commit(reg, "Ada", "Lovelace")
    last = httpx.get(f"{reg}/queries/LastNameFrequencies", timeout=5)
    assert last.headers.get("cache-control") == "no-store"
    assert last.json()["body"]["rows"] == [{"lastname": "Lovelace", "count": 1}]
    first = httpx.get(f"{reg}/queries/FirstNameFrequencies", timeout=5).json()["body"]["rows"]
    assert first == [{"firstname": "Ada", "count": 1}]
    pub = httpx.get(f"{reg}/queries/PublicAggregates", timeout=5).json()["body"]
    assert pub["active_count"] == 1
    me = httpx.get(f"{reg}/queries/PersonalStatus", params={"id": vid}, timeout=5).json()["body"]
    assert me["@type"] == "ZTE.PersonalViewAck"
    assert "Lovelace" not in me.get("note", "")
    off = httpx.get(
        f"{reg}/queries/OfficialVoterRecord",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert off.status_code == 200
    assert off.json()["body"]["family_name"] == "Lovelace"
    leak = httpx.get(f"{reg}/queries/OfficialVoterRecord", params={"id": vid}, timeout=5)
    assert leak.status_code == 401


def test_cutoff_hides_new_from_mirror(reg: str) -> None:
    old = _commit(reg, "Old", "Name")
    r = _cmd(reg, "PublishRollCutoff", "gov", {"cutoff_at": "2026-12-15T20:00:01Z"})
    assert r.status_code == 200
    new = _commit(reg, "New", "Name")
    mirror = httpx.get(
        f"{reg}/queries/PrecinctMirror", params={"precinct_id": "p1"}, timeout=5
    ).json()["body"]
    ids = {v["id"] for v in mirror["voters"]}
    assert old in ids
    assert new not in ids
    assert mirror["cutoff_at"] == "2026-12-15T20:00:01Z"


def test_define_contest_gov_only(reg: str) -> None:
    denied = _cmd(
        reg,
        "DefineContest",
        "party-a",
        {"kind": "candidate_office", "name": "Mayor"},
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "gov_required"
    ok = _cmd(
        reg,
        "DefineContest",
        "gov",
        {"kind": "candidate_office", "name": "Mayor"},
    )
    assert ok.status_code == 200, ok.text
    listed = httpx.get(
        f"{reg}/queries/ListContests",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert listed.status_code == 200
    names = [c["name"] for c in listed.json()["body"]["contests"]]
    assert "Mayor" in names


def test_canary_bind_matches_python(reg: str) -> None:
    stuffed = _cmd(
        reg,
        "LoadCanaryEnvelope",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": "2026-12-17T08:00:00Z",
            "slip_ids": ["slip-1"],
        },
    )
    assert stuffed.status_code == 200, stuffed.text
    status = httpx.get(
        f"{reg}/queries/CanaryEnvelopeStatus",
        params={"precinct_id": "p1", "hour_window_start": "2026-12-17T08:00:00Z"},
        timeout=5,
    )
    assert status.status_code == 200
    assert status.json()["body"]["remaining"] == 1
    claim = _cmd(
        reg,
        "RecordCanaryClaim",
        "gov",
        {
            "precinct_id": "p1",
            "hour_window_start": "2026-12-17T08:00:00Z",
            "slip_id": "slip-1",
            "coupon_c": "secret-c",
            "printed_code": "U-CANARY-1",
        },
    )
    assert claim.status_code == 200, claim.text
    expect = hashlib.sha256(b"ZTE.CanaryBind\n" + b"secret-c" + b"U-CANARY-1").hexdigest()
    assert claim.json()["bind_sha256"] == expect


def test_revoke_hardware_key_stops_that_piv(reg: str) -> None:
    extra = _cmd(reg, "EnrollHardwareKey", "gov", {"key_id": "gov-spare", "role": "official"})
    assert extra.status_code == 200, extra.text
    gone = _cmd(reg, "RevokeHardwareKey", "gov", {"key_id": "gov-spare", "reason": "stolen"})
    assert gone.status_code == 200, gone.text
    assert gone.json()["last_key_for_seat"] is False
    denied = _cmd(reg, "EnrollHardwareKey", "gov-spare", {"key_id": "gov-spare-2"})
    assert denied.status_code == 401
    listed = httpx.get(
        f"{reg}/queries/HardwareKey",
        params={"id": "gov-spare"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert listed.status_code == 200
    assert listed.json()["body"]["valid"] is False
    last = _cmd(reg, "RevokeHardwareKey", "gov", {"key_id": "civic", "reason": "stolen civic card"})
    assert last.status_code == 200
    assert last.json()["last_key_for_seat"] is True
    civic = _cmd(reg, "EndorsePending", "civic", {"proposal_id": "nope"})
    assert civic.status_code == 401


def test_precinct_scope_and_compensate(reg: str) -> None:
    extra = _cmd(
        reg,
        "EnrollHardwareKey",
        "gov",
        {"key_id": "gov-dunes", "role": "official", "precinct_scope": "lane-dunes"},
    )
    assert extra.status_code == 200, extra.text
    denied = _cmd(
        reg,
        "RegisterVoter",
        "gov-dunes",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Bill",
            "family_name": "Oak",
            "precinct_id": "lane-oakridge",
        },
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "out_of_scope"
    allowed = _cmd(
        reg,
        "RegisterVoter",
        "gov-dunes",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Dune",
            "family_name": "Clerk",
            "precinct_id": "lane-dunes",
        },
    )
    assert allowed.status_code == 200
    vid = _commit(reg, "Undo", "Me", "p1")
    party = _cmd(
        reg,
        "CompensateCommand",
        "party-a",
        {"target_id": vid, "reason": "wrong precinct"},
    )
    assert party.status_code == 403
    ok = _cmd(
        reg,
        "CompensateCommand",
        "gov",
        {"target_id": vid, "reason": "star write"},
    )
    assert ok.status_code == 200, ok.text
    rec = httpx.get(
        f"{reg}/queries/OfficialVoterRecord",
        params={"id": vid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert rec.status_code == 200
    assert rec.json()["body"]["valid"] is False
    listed = httpx.get(
        f"{reg}/queries/Compensation",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert listed.status_code == 200
    assert listed.json()["body"]["compensations"]


def test_define_party_and_enroll_email(reg: str) -> None:
    denied = _cmd(
        reg,
        "DefineParty",
        "party-a",
        {"abbreviation": "DEM", "name": "Democratic"},
    )
    assert denied.status_code == 403
    ok = _cmd(
        reg,
        "DefineParty",
        "gov",
        {"abbreviation": "DEM", "name": "Democratic"},
    )
    assert ok.status_code == 200, ok.text
    listed = httpx.get(
        f"{reg}/queries/ListParties",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert listed.status_code == 200
    names = [p["abbreviation"] for p in listed.json()["body"]["parties"]]
    assert "DEM" in names
    extra = _cmd(
        reg,
        "EnrollHardwareKey",
        "gov",
        {
            "key_id": "gov-mail",
            "email": "clerk@lane.example.test",
            "role": "clerk",
            "seat_id": "gov",
        },
    )
    assert extra.status_code == 200, extra.text
    one = httpx.get(
        f"{reg}/queries/HardwareKey",
        params={"id": "gov-mail"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert one.status_code == 200
    assert one.json()["body"]["email"] == "clerk@lane.example.test"
    steal = _cmd(
        reg,
        "EnrollHardwareKey",
        "civic",
        {"key_id": "civic-bill", "seat_id": "gov", "email": "bill@example.test"},
    )
    assert steal.status_code == 403
    assert steal.json()["code"] == "cannot_enroll"
    matrix = httpx.get(
        f"{reg}/queries/CommandMatrix",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert matrix.status_code == 200, matrix.text
    body = matrix.json()["body"]
    assert body["endorsement_policy"]["m"] == 3
    assert body["endorsement_policy"]["n"] == 5
    assert body["cells"]["RegisterVoter"]["observer"] == "refuse"
    obs = _cmd(
        reg,
        "EnrollHardwareKey",
        "gov",
        {"key_id": "obs-1", "seat_id": "civic", "role": "observer"},
    )
    assert obs.status_code == 200, obs.text
    denied_role = _cmd(
        reg,
        "RegisterVoter",
        "obs-1",
        {
            "@type": "ZTE.RegisterVoter",
            "given_name": "Ada",
            "family_name": "Lovelace",
            "precinct_id": "p1",
        },
    )
    assert denied_role.status_code == 403
    assert denied_role.json()["code"] == "unauthorized_role"


def test_reporting_unit_and_event_log(reg: str) -> None:
    denied = _cmd(
        reg,
        "DefineReportingUnit",
        "party-a",
        {"Type": "precinct", "name": "101"},
    )
    assert denied.status_code == 403
    ok = _cmd(
        reg,
        "DefineReportingUnit",
        "gov",
        {"Type": "precinct", "name": "101"},
    )
    assert ok.status_code == 200, ok.text
    listed = httpx.get(
        f"{reg}/queries/ListReportingUnits",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert listed.status_code == 200
    names = [u.get("Name") for u in listed.json()["body"]["items"]]
    assert "101" in names
    ev = _cmd(
        reg,
        "RecordElectionEvent",
        "gov",
        {"Type": "StartElection", "Description": "polls open"},
    )
    assert ev.status_code == 200, ev.text
    log = httpx.get(
        f"{reg}/queries/ElectionEventLog",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert log.status_code == 200
    types = [e.get("Type") for e in log.json()["body"]["events"]]
    assert "StartElection" in types
    eid = ev.json()["id"]
    hist = httpx.get(
        f"{reg}/queries/RecordHistory",
        params={"id": eid},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    assert hist.status_code == 200, hist.text
    lines = hist.json()["body"]["lines"]
    assert any(l.get("who") == "gov" for l in lines)
    assert any("Event" in (l.get("what") or "") or l.get("what", "").endswith("RecordElectionEvent") for l in lines)


def test_submit_election_definition_all_or_none(reg: str) -> None:
    denied = _cmd(reg, "SubmitElectionDefinition", "party-a", {"items": []})
    assert denied.status_code == 403
    bad = _cmd(
        reg,
        "SubmitElectionDefinition",
        "gov",
        {
            "items": [
                {
                    "command": "DefineContest",
                    "body": {"name": "Mayor", "kind": "candidate_office"},
                },
                {
                    "command": "DefineOption",
                    "body": {
                        "contest_id": "missing",
                        "name": "Dan",
                        "sequence": ["🐴", "🍎"],
                    },
                },
            ]
        },
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == "no_contest"
    listed = httpx.get(
        f"{reg}/queries/ListContests",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    names = [c["name"] for c in listed.json()["body"]["contests"]]
    assert "Mayor" not in names
    ok = _cmd(
        reg,
        "SubmitElectionDefinition",
        "gov",
        {
            "items": [
                {
                    "command": "DefineContest",
                    "body": {
                        "name": "US Senate",
                        "kind": "candidate_office",
                        "options": [
                            {"name": "Ada", "sequence": ["🐴", "🍎"]},
                        ],
                    },
                }
            ]
        },
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["status"] == "accepted"
    listed = httpx.get(
        f"{reg}/queries/ListContests",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    )
    names = [c["name"] for c in listed.json()["body"]["contests"]]
    assert "US Senate" in names


def test_named_vouch_tree_and_command_subset(reg: str) -> None:
    front = _cmd(
        reg,
        "EnrollHardwareKey",
        "gov",
        {
            "key_id": "front-desk",
            "seat_id": "gov",
            "role": "official",
            "email": "desk@lane.example.test",
            "precinct_scope": "springfield",
            "may_commands": ["RegisterVoter", "SoftDeleteVoter"],
        },
    )
    assert front.status_code == 200, front.text
    assert front.json()["vouched_by"] == "gov"
    typeset = _cmd(
        reg,
        "DefineContest",
        "front-desk",
        {"name": "Mayor", "kind": "candidate_office", "vote_for": 1},
    )
    assert typeset.status_code == 403
    assert typeset.json()["code"] == "command_not_granted"
    chair = _cmd(
        reg,
        "EnrollHardwareKey",
        "gov",
        {
            "key_id": "dem-chair",
            "seat_id": "party-a",
            "role": "party",
            "precinct_scope": "springfield",
            "may_enroll": ["observer", "precinct"],
            "may_commands": ["EnrollHardwareKey", "EndorsePending", "RevokeHardwareKey"],
        },
    )
    assert chair.status_code == 200, chair.text
    official = _cmd(
        reg,
        "EnrollHardwareKey",
        "dem-chair",
        {"key_id": "sneaky", "role": "official"},
    )
    assert official.status_code == 403
    assert official.json()["code"] == "cannot_enroll"
    widen = _cmd(
        reg,
        "EnrollHardwareKey",
        "dem-chair",
        {
            "key_id": "wide",
            "role": "observer",
            "precinct_scope": "*",
        },
    )
    assert widen.status_code == 403
    assert widen.json()["code"] == "scope_widen"
    watcher = _cmd(
        reg,
        "EnrollHardwareKey",
        "dem-chair",
        {
            "key_id": "charlie",
            "seat_id": "party-a",
            "role": "observer",
            "precinct_scope": "springfield",
        },
    )
    assert watcher.status_code == 200, watcher.text
    assert watcher.json()["vouched_by"] == "dem-chair"
    listed = httpx.get(
        f"{reg}/queries/ListHardwareKeys",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    ).json()["body"]["keys"]
    by_id = {k["key_id"]: k for k in listed}
    assert by_id["charlie"]["vouched_by"] == "dem-chair"
    assert by_id["front-desk"]["may_commands"] == "RegisterVoter,SoftDeleteVoter"
    gone = _cmd(
        reg,
        "RevokeHardwareKey",
        "gov",
        {"key_id": "dem-chair", "reason": "left the county"},
    )
    assert gone.status_code == 200, gone.text
    still = httpx.get(
        f"{reg}/queries/HardwareKey",
        params={"id": "charlie"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
        timeout=5,
    ).json()["body"]
    assert still["valid"] is True
    assert still["vouched_by"] == "dem-chair"
    again = _cmd(
        reg,
        "EnrollHardwareKey",
        "dem-chair",
        {"key_id": "delta", "role": "observer", "precinct_scope": "springfield"},
    )
    assert again.status_code == 401
