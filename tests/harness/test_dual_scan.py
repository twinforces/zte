"""Dual-scan agrees on vote boxes. Pixel dust is not a mismatch."""

from __future__ import annotations

import importlib.util
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import HEIGHT, layout_ballot, paint_book_png
from wire_read import interpret_contest, png_to_wire, wires_agree

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_dual", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _book(marked: set[str] | None = None, printed: str | None = None):
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": printed or "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
        "title": "Dual Scan Town 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "vote_for": 1,
                "options": [
                    {
                        "id": "dan",
                        "name": "Dan Sullivan",
                        "party_id": "a",
                        "sequence": ["🐴", "🍎"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada Lovelace",
                        "party_id": "a",
                        "sequence": ["🐴", "⚽"],
                    },
                ],
            }
        ],
    }
    book, errors = layout_ballot(spec)
    assert errors == []
    png = paint_book_png(book, marked)
    return book, png


def _dust(png: bytes) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    im.putpixel((10, HEIGHT // 2), 0)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_empty_and_marked_round_trip() -> None:
    book, empty = _book(set())
    _, marked = _book({"dan"})
    w0 = png_to_wire(empty, book, printed_code=book["printed_code"])
    w1 = png_to_wire(marked, book, printed_code=book["printed_code"])
    assert {m["option_id"]: m["state"] for m in w0["marks"]} == {
        "ada": "no_mark",
        "dan": "no_mark",
    }
    assert {m["option_id"]: m["state"] for m in w1["marks"]} == {
        "ada": "no_mark",
        "dan": "mark",
    }


def test_dust_outside_ovals_still_agrees() -> None:
    book, marked = _book({"dan"})
    dusty = _dust(marked)
    assert dusty != marked
    a = png_to_wire(marked, book, printed_code=book["printed_code"])
    b = png_to_wire(dusty, book, printed_code=book["printed_code"])
    assert wires_agree(a, b)


def test_vote_for_one_argmax_and_tie() -> None:
    states = interpret_contest(
        [("dan", 0.9), ("ada", 0.12)], vote_for=1, threshold=0.10
    )
    assert states == {"dan": "mark", "ada": "no_mark"}
    tied = interpret_contest(
        [("dan", 0.40), ("ada", 0.38)], vote_for=1, threshold=0.10
    )
    assert tied == {"dan": "mark", "ada": "mark"}


def test_commit_image_pair_http() -> None:
    from board import MemoryBulletinBoard

    create_app = _capture_create_app()
    bb = MemoryBulletinBoard()
    client = TestClient(create_app(bulletin=bb))
    book, marked = _book({"ada"})
    dusty = _dust(marked)
    other = _book({"dan"})[1]
    a = client.put("/objects", content=marked).json()["png_sha256"]
    b = client.put("/objects", content=dusty).json()["png_sha256"]
    c = client.put("/objects", content=other).json()["png_sha256"]
    ok = client.post(
        "/commands/CommitImagePair",
        json={
            "body": {
                "pair_id": "pair-1",
                "png_sha256_a": a,
                "png_sha256_b": b,
                "book": book,
                "vote_for": {"mayor": 1},
            }
        },
    )
    assert ok.status_code == 200, ok.text
    wire = ok.json()["body"]["wire"]
    assert {m["option_id"]: m["state"] for m in wire["marks"]}["ada"] == "mark"
    bad = client.post(
        "/commands/CommitImagePair",
        json={
            "body": {
                "pair_id": "pair-2",
                "png_sha256_a": a,
                "png_sha256_b": c,
                "book": book,
                "vote_for": {"mayor": 1},
            }
        },
    )
    assert bad.status_code == 409
    assert bad.json()["code"] == "dual_scan_mismatch"
    q = client.get("/queries/ScanDisagreement", params={"id": "pair-2"})
    assert q.status_code == 200
    assert q.json()["body"]["@type"] == "ZTE.ScanDisagreement"
    assert q.json()["body"]["pair_id"] == "pair-2"
    missing = client.get("/queries/ScanDisagreement", params={"id": "no-such"})
    assert missing.status_code == 404
    listed_bb = bb.latest("ZTE.ScanDisagreement")
    assert listed_bb is not None
    assert listed_bb["pair_id"] == "pair-2"
    assert "wire_a" not in listed_bb
    assert "wire_b" not in listed_bb
    listed = client.get("/queries/ImageSet").json()["body"]
    assert len(listed["commitments"]) == 1
    assert len(listed["disagreements"]) == 1
    unc = client.get("/queries/UncountableSheets").json()["body"]
    assert unc["@type"] == "ZTE.UncountableSheetList"
    assert unc["sheets"][0]["reason"] == "dual_scan_mismatch"
    close = client.get("/queries/PrecinctClose").json()["body"]
    assert close["sheets"]["uncountable"] >= 1
    assert listed["commitments"][0]["png_sha256"] != listed["commitments"][0]["png_sha256_b"]


def test_scan_disagreement_official_alert_omits_pair_id() -> None:
    from observability import MemoryObservabilityDriver
    from notify import MemoryNotificationDriver

    create_app = _capture_create_app()
    obs = MemoryObservabilityDriver()
    inner = MemoryNotificationDriver()
    client = TestClient(create_app(observability=obs, notification_driver=inner))
    book, marked = _book({"ada"})
    other = _book({"dan"})[1]
    a = client.put("/objects", content=marked).json()["png_sha256"]
    c = client.put("/objects", content=other).json()["png_sha256"]
    bad = client.post(
        "/commands/CommitImagePair",
        json={
            "body": {
                "pair_id": "pair-secret",
                "png_sha256_a": a,
                "png_sha256_b": c,
                "book": book,
                "vote_for": {"mayor": 1},
            }
        },
    )
    assert bad.status_code == 409
    assert inner.sent[-1]["payload"]["kind"] == "disagreement"
    assert "pair-secret" not in str(inner.sent[-1]["payload"])
    names = [c["name"] for c in obs.counts]
    assert "send.NotificationDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "pair-secret" not in blob
    assert a not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
    h = TestClient(_capture_create_app()()).get("/health").json()
    assert h["notification"] == "NullNotificationDriver"


def test_pair_scan_passes_by_u_not_order() -> None:
    u1 = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
    u2 = "ffffffff-bbbb-4ccc-8ddd-eeeeeeeeeeee"
    book1, a1 = _book({"dan"}, printed=u1)
    _, a2 = _book({"ada"}, printed=u2)
    b1 = _rotate_if_possible(a1)
    b2 = _rotate_if_possible(a2)
    client = TestClient(_capture_create_app()())
    sha = lambda png: client.put("/objects", content=png).json()["png_sha256"]
    pass_a = [sha(a1), sha(a2)]
    pass_b = [sha(b2), sha(b1)]
    r = client.post(
        "/commands/PairScanPasses",
        json={
            "body": {
                "book": book1,
                "png_sha256s_a": pass_a,
                "png_sha256s_b": pass_b,
                "vote_for": {"mayor": 1},
            }
        },
    )
    assert r.status_code == 200, r.text
    pairs = r.json()["pairs"]
    assert len(pairs) == 2
    assert all(p["ok"] for p in pairs)
    assert r.json()["unmatched_a"] == []
    assert r.json()["unmatched_b"] == []


def _rotate_if_possible(png: bytes) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    buf = BytesIO()
    im.transpose(Image.ROTATE_180).save(buf, format="PNG")
    return buf.getvalue()
