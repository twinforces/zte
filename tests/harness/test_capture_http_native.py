"""Go/Rust scanning CQRS HTTP. Python is tests only."""

from __future__ import annotations

import hashlib

import httpx
import pytest

from hand_marks import kitchen_book, light_tick_on
from hopper import permute
from native_cqrs import ROOT, need_bin, spawn

# 1x1 PNG
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c63000100000500010d0a2db40000000049454e44ae426082"
)
PNG_B = PNG + b"\x00"

BINS = {
    "go": (
        ROOT / "services" / "capture" / "http-go" / "build" / "zte-capture-go",
        ROOT / "services" / "capture" / "http-go" / "build.sh",
        "go",
    ),
    "rust": (
        ROOT / "services" / "capture" / "http-rust" / "target" / "release" / "zte-capture-rust",
        ROOT / "services" / "capture" / "http-rust" / "build.sh",
        "cargo",
    ),
}


@pytest.fixture(params=["go", "rust"])
def cap(request):
    path, build, tool = BINS[request.param]
    binary = need_bin(path, build, tool)
    yield from spawn(binary)


def _cmd(base: str, name: str, body: dict) -> httpx.Response:
    return httpx.post(f"{base}/commands/{name}", json={"body": body}, timeout=5)


def test_health_xml_hard_delete(cap: str) -> None:
    h = httpx.get(f"{cap}/health", timeout=5).json()
    assert h["ok"] is True
    assert h["service"] == "capture"
    assert h["runtime"] in ("go", "rust")
    assert h["imaging"] == "lab-hopper"
    bad = _cmd(cap, "HardDeleteVoter", {"id": "x"})
    assert bad.status_code == 400
    assert bad.json()["code"] == "hard_delete_forbidden"
    xml = httpx.post(
        f"{cap}/commands/ScanNext",
        content=b"<scan/>",
        headers={"Content-Type": "application/xml"},
        timeout=5,
    )
    assert xml.status_code == 400
    assert xml.json()["code"] == "xml_forbidden"


def test_png_hopper_scan_and_shuffle(cap: str) -> None:
    a = httpx.put(f"{cap}/objects", content=PNG, headers={"Content-Type": "image/png"}, timeout=5)
    b = httpx.put(f"{cap}/objects", content=PNG_B, headers={"Content-Type": "image/png"}, timeout=5)
    assert a.status_code == 200
    sha_a = a.json()["png_sha256"]
    sha_b = b.json()["png_sha256"]
    assert sha_a == hashlib.sha256(PNG).hexdigest()
    load = _cmd(cap, "LoadLabHopper", {"png_sha256s": [sha_a, sha_b]})
    assert load.status_code == 200
    shuf = _cmd(cap, "ShuffleLabHopper", {"seed": "lab-1"})
    assert shuf.status_code == 200
    expect = [hashlib.sha256(p).hexdigest() for p in permute([PNG, PNG_B], "lab-1")]
    assert shuf.json()["order"] == expect
    scan = _cmd(cap, "ScanNext", {"source": "lab"})
    assert scan.status_code == 200
    body = scan.json()["body"]
    assert body["@type"] == "ZTE.ImageCapture"
    assert "total" not in body
    listed = httpx.get(f"{cap}/queries/ListCaptures", timeout=5)
    assert listed.headers.get("cache-control") == "no-store"
    assert len(listed.json()["body"]["captures"]) == 1
    _cmd(cap, "ScanNext", {"source": "lab"})
    empty2 = _cmd(cap, "ScanNext", {"source": "lab"})
    assert empty2.status_code == 409
    assert empty2.json()["code"] == "hopper_empty"


def test_absentee_in_person_overrides_mail(cap: str) -> None:
    got = _cmd(cap, "RecordMailReceived", {"person_id": "ann", "printed_code": "Um"})
    assert got.status_code == 200, got.text
    assert _cmd(cap, "RecordMailCounted", {"printed_code": "Um"}).status_code == 200
    assert _cmd(cap, "RecordCheckIn", {"person_id": "ann"}).status_code == 200
    issued = _cmd(cap, "RecordBallotIssued", {"person_id": "ann", "printed_code": "Up"})
    assert issued.status_code == 200, issued.text
    listed = httpx.get(f"{cap}/queries/AbsenteeReconciliation", timeout=5).json()["body"]
    assert listed["@type"] == "ZTE.AbsenteeReconciliationList"
    assert listed["reconciliations"][0]["mail_u"] == "Um"
    _cmd(cap, "RecordCheckIn", {"person_id": "bob"})
    _cmd(cap, "RecordBallotIssued", {"person_id": "bob", "printed_code": "Up2"})
    late = _cmd(cap, "RecordMailReceived", {"person_id": "bob", "printed_code": "Um-late"})
    assert late.status_code == 409
    assert late.json()["code"] == "already_voted_in_person"
    clone = _cmd(cap, "RecordMailReceived", {"person_id": "c", "printed_code": "Um"})
    assert clone.status_code == 409
    assert clone.json()["code"] == "duplicate_u"


def test_door_logs(cap: str) -> None:
    assert _cmd(cap, "RecordCheckIn", {"person_id": "p1"}).status_code == 200
    issued = _cmd(cap, "RecordBallotIssued", {"person_id": "p1", "printed_code": "U-1"})
    assert issued.status_code == 200
    unused = _cmd(cap, "RecordUnusedStock", {"count": 10})
    assert unused.status_code == 200
    close = httpx.get(f"{cap}/queries/PrecinctClose", timeout=5).json()["body"]
    assert close["people"]["checked_in"] == 1
    assert close["sheets"]["supplied"] == 1
    assert close["sheets"]["unused"] == 10


def _wire(state: str) -> dict:
    return {
        "ballot_id": "U-1",
        "marks": [{"option_id": "dan", "state": state}],
    }


def test_commit_pair_publish_public_object(cap: str) -> None:
    a = httpx.put(f"{cap}/objects", content=PNG, headers={"Content-Type": "image/png"}, timeout=5)
    b = httpx.put(f"{cap}/objects", content=PNG_B, headers={"Content-Type": "image/png"}, timeout=5)
    sha_a = a.json()["png_sha256"]
    sha_b = b.json()["png_sha256"]
    book = {"faces": []}
    missing = _cmd(
        cap,
        "CommitImagePair",
        {"png_sha256_a": sha_a, "png_sha256_b": sha_b, "book": book},
    )
    assert missing.status_code == 400
    assert missing.json()["code"] == "missing_wires"
    disagree = _cmd(
        cap,
        "CommitImagePair",
        {
            "png_sha256_a": sha_a,
            "png_sha256_b": sha_b,
            "book": book,
            "wire_a": _wire("mark"),
            "wire_b": _wire("no_mark"),
        },
    )
    assert disagree.status_code == 409
    assert disagree.json()["code"] == "scan_disagreement"
    ok = _cmd(
        cap,
        "CommitImagePair",
        {
            "png_sha256_a": sha_a,
            "png_sha256_b": sha_b,
            "book": book,
            "pair_id": "pair-1",
            "wire_a": _wire("mark"),
            "wire_b": _wire("mark"),
        },
    )
    assert ok.status_code == 200, ok.text
    pub = _cmd(cap, "PublishImages", {"image_set_id": "set-1"})
    assert pub.status_code == 200, pub.text
    listed = httpx.get(f"{cap}/queries/PublishedImageSet", params={"id": "set-1"}, timeout=5)
    assert listed.status_code == 200
    cleaned = listed.json()["body"]["sheets"][0]["cleaned_png_sha256"]
    public = httpx.get(f"{cap}/public/objects/{cleaned}", timeout=5)
    assert public.status_code == 200
    assert public.headers["content-type"].startswith("image/png")
    inv = httpx.get(f"{cap}/queries/CardInventory", timeout=5)
    assert inv.status_code == 200
    assert inv.headers.get("cache-control") == "no-store"
    boxes = inv.json()["body"]["boxes"]
    assert boxes[0]["container_id"] == "unboxed"
    assert boxes[0]["sheet_count"] == 1
    gal = httpx.get(f"{cap}/queries/CloseContestGallery", timeout=5)
    assert gal.status_code == 200
    assert gal.json()["body"]["@type"] == "ZTE.CloseContestGallery"
    lat = httpx.get(f"{cap}/queries/LogicAndAccuracy", timeout=5)
    assert lat.status_code == 200
    lat_body = lat.json()["body"]
    assert lat_body["@type"] == "ZTE.LogicAndAccuracyReport"
    assert lat_body["sheet_count"] == 1
    assert len(lat_body["report_sha256"]) == 64


def test_card_inventory_and_two_party_log(cap: str) -> None:
    a = httpx.put(f"{cap}/objects", content=PNG, headers={"Content-Type": "image/png"}, timeout=5)
    sha = a.json()["png_sha256"]
    ok = _cmd(
        cap,
        "CommitImagePair",
        {
            "png_sha256_a": sha,
            "png_sha256_b": sha,
            "book": {"faces": []},
            "pair_id": "pair-box",
            "container_id": "tote-7",
            "device_id": "scanstation-3",
            "scan_pass": "1",
            "wire_a": _wire("mark"),
            "wire_b": _wire("mark"),
        },
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["body"]["container_id"] == "tote-7"
    inv = httpx.get(f"{cap}/queries/CardInventory", timeout=5).json()["body"]
    assert inv["@type"] == "ZTE.CardInventory"
    assert inv["boxes"][0]["container_id"] == "tote-7"
    assert "U-1" in inv["boxes"][0]["printed_codes"]
    same = httpx.post(
        f"{cap}/commands/RecordBallotInterpretation",
        json={
            "meta": {"actor_key_id": "party-a"},
            "body": {
                "printed_code": "U-1",
                "party_id": "DEM",
                "marks": [{"option_id": "dan", "state": "no_mark"}],
            },
        },
        timeout=5,
    )
    assert same.status_code == 200, same.text
    bad = httpx.post(
        f"{cap}/commands/RecordBallotInterpretation",
        json={
            "meta": {"actor_key_id": "party-b"},
            "body": {
                "printed_code": "U-1",
                "party_id": "DEM",
                "marks": [{"option_id": "dan", "state": "mark"}],
            },
        },
        timeout=5,
    )
    assert bad.status_code == 409
    assert bad.json()["code"] == "same_party"
    split = httpx.post(
        f"{cap}/commands/RecordBallotInterpretation",
        json={
            "meta": {"actor_key_id": "party-b"},
            "body": {
                "printed_code": "U-1",
                "party_id": "REP",
                "marks": [{"option_id": "dan", "state": "mark"}],
            },
        },
        timeout=5,
    )
    assert split.status_code == 200, split.text
    assert split.json()["body"]["status"] == "disagreed"
    log = httpx.get(f"{cap}/queries/AdjudicationLog", timeout=5).json()["body"]
    assert log["entries"][0]["original_marks"][0]["state"] == "mark"
    assert log["entries"][0]["status"] == "disagreed"


def test_light_tick_native_is_unreadable(cap: str) -> None:
    book = kitchen_book()
    png = light_tick_on(book, "ada")
    put = httpx.put(
        f"{cap}/objects",
        content=png,
        headers={"Content-Type": "image/png"},
        timeout=30,
    )
    assert put.status_code == 200, put.text
    sha = put.json()["png_sha256"]
    u = book["printed_code"]
    wire = {
        "ballot_id": u,
        "marks": [
            {"option_id": "ada", "state": "no_mark"},
            {"option_id": "dan", "state": "no_mark"},
        ],
    }
    ok = httpx.post(
        f"{cap}/commands/CommitImagePair",
        json={
            "body": {
                "png_sha256_a": sha,
                "png_sha256_b": sha,
                "book": book,
                "pair_id": u,
                "vote_for": {"mayor": 1},
                "wire_a": wire,
                "wire_b": wire,
            }
        },
        timeout=30,
    )
    assert ok.status_code == 200, ok.text
    q = httpx.get(f"{cap}/queries/MarginalMarkQueue", timeout=30).json()["body"]
    assert q["sheet_count"] == 1
    assert "unreadable" in q["sheets"][0]["classes"]
    gal = httpx.get(
        f"{cap}/queries/CloseContestGallery",
        params={"id": "mayor"},
        timeout=30,
    ).json()["body"]
    assert gal["@type"] == "ZTE.CloseContestGallery"
    assert gal["oval_count"] >= 2
