"""Write-in CQRS: crop camera PNG, humans mark a list. No OCR. No silent majority."""

from __future__ import annotations

import base64
import importlib.util
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from board import MemoryBulletinBoard
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png
from observability import MemoryObservabilityDriver
from notify import MemoryNotificationDriver
from writein import NOT_ON_LIST

_APP = Path(__file__).resolve().parents[2] / "services" / "counting" / "app.py"


def _create_app():
    spec = importlib.util.spec_from_file_location("zte_counting_app_writein", _APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict):
    return client.post(f"/commands/{name}", json={"body": body})


def _mayor():
    spec = {
        "ballot_style_id": "style-fixtures",
        "printed_code": "U-FIX-1",
        "title": "Fixture Municipal 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🦊"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "vote_for": 1,
                "write_in": True,
                "options": [
                    {
                        "id": "dan",
                        "name": "Dan Sullivan",
                        "party_id": "a",
                        "sequence": ["🦊", "💀"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada Lovelace",
                        "party_id": "a",
                        "sequence": ["🦊", "🎃"],
                    },
                ],
            }
        ],
    }
    book, errors = layout_ballot(spec)
    assert errors == []
    return book


def _wire(*marked: str) -> dict:
    ids = ["ada", "dan", "mayor:write-in"]
    return {
        "@type": "ZTE.WireBallot",
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": oid, "state": "mark" if oid in marked else "no_mark"}
            for oid in ids
        ],
    }


def _ink(book: dict) -> bytes:
    png = paint_book_png(book, {"mayor:write-in"})
    box = book["faces"][0]["write_in_boxes"][0]
    im = Image.open(BytesIO(png)).convert("L")
    d = ImageDraw.Draw(im)
    d.line(
        [
            (box["x"] + 8, box["y"] + box["height"] // 2),
            (box["x"] + box["width"] - 8, box["y"] + box["height"] // 2),
        ],
        fill=0,
        width=3,
    )
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_crop_then_humans_agree() -> None:
    client = TestClient(_create_app()())
    book = _mayor()
    empty = _cmd(
        client,
        "CropOccupiedWriteIns",
        {
            "book": book,
            "wire": _wire("dan"),
            "png_base64": base64.b64encode(paint_book_png(book, {"dan"})).decode(),
        },
    )
    assert empty.status_code == 200
    assert empty.json()["crops"] == []
    cropped = _cmd(
        client,
        "CropOccupiedWriteIns",
        {
            "book": book,
            "wire": _wire("mayor:write-in"),
            "png_base64": base64.b64encode(_ink(book)).decode(),
        },
    )
    assert cropped.status_code == 200, cropped.text
    rows = cropped.json()["crops"]
    assert len(rows) == 1
    assert rows[0]["@type"] == "ZTE.WriteInCrop"
    assert "png" not in rows[0]
    cid = rows[0]["id"]
    png = client.get(f"/writein-crops/{cid}")
    assert png.status_code == 200
    assert png.headers["content-type"].startswith("image/png")
    agree = _cmd(
        client,
        "RecordWriteInMarks",
        {
            "crop_id": cid,
            "registered": ["write-in-pat", "write-in-lee"],
            "marks": [
                {"actor_id": "a", "choice": "write-in-pat"},
                {"actor_id": "b", "choice": "write-in-pat"},
            ],
        },
    )
    assert agree.status_code == 200, agree.text
    assert agree.json()["body"]["choice"] == "write-in-pat"
    marked = client.get("/queries/WriteInMarks", params={"id": cid})
    assert marked.status_code == 200
    assert marked.json()["body"]["choice"] == "write-in-pat"
    assert marked.json()["body"]["status"] == "agreed"
    retry = _cmd(
        client,
        "RecordWriteInMarks",
        {
            "crop_id": cid,
            "registered": ["write-in-pat", "write-in-lee"],
            "marks": [
                {"actor_id": "a", "choice": "write-in-pat"},
                {"actor_id": "b", "choice": "write-in-pat"},
            ],
        },
    )
    assert retry.status_code == 200


def test_writein_marks_query_meter_omits_crop_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    book = _mayor()
    cropped = _cmd(
        client,
        "CropOccupiedWriteIns",
        {
            "book": book,
            "wire": _wire("mayor:write-in"),
            "png_base64": base64.b64encode(_ink(book)).decode(),
        },
    )
    cid = cropped.json()["crops"][0]["id"]
    _cmd(
        client,
        "RecordWriteInMarks",
        {
            "crop_id": cid,
            "registered": ["write-in-pat", "write-in-lee"],
            "marks": [
                {"actor_id": "a", "choice": "write-in-pat"},
                {"actor_id": "b", "choice": "write-in-pat"},
            ],
        },
    )
    r = client.get("/queries/WriteInMarks", params={"id": cid})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.WriteInMarks" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert cid not in blob
    assert "write-in-pat" not in blob


def test_human_split_is_detected() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_create_app()(bulletin=bb))
    book = _mayor()
    cropped = _cmd(
        client,
        "CropOccupiedWriteIns",
        {
            "book": book,
            "wire": _wire("mayor:write-in"),
            "png_base64": base64.b64encode(_ink(book)).decode(),
        },
    )
    cid = cropped.json()["crops"][0]["id"]
    split = _cmd(
        client,
        "RecordWriteInMarks",
        {
            "crop_id": cid,
            "registered": ["write-in-pat", "write-in-lee"],
            "marks": [
                {"actor_id": "a", "choice": "write-in-pat"},
                {"actor_id": "b", "choice": NOT_ON_LIST},
            ],
        },
    )
    assert split.status_code == 409
    ev = split.json()["body"]
    assert ev["@type"] == "ZTE.WriteInDisagreement"
    assert "no silent majority" in split.json()["message"]
    assert ev.get("winner") is None
    listed = bb.latest("ZTE.WriteInDisagreement")
    assert listed is not None
    assert listed["crop_id"] == cid
    q = client.get("/queries/WriteInDisagreement", params={"id": cid})
    assert q.status_code == 200
    assert q.json()["body"]["crop_id"] == cid
    marks = client.get("/queries/WriteInMarks", params={"id": cid})
    assert marks.status_code == 200
    assert marks.json()["body"]["status"] == "disagreed"
    assert marks.json()["body"]["choice"] is None
    missing = client.get("/queries/WriteInDisagreement", params={"id": "no-such"})
    assert missing.status_code == 404


def test_writein_disagreement_official_alert_omits_crop_id() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryNotificationDriver()
    client = TestClient(
        _create_app()(observability=obs, notification_driver=inner)
    )
    book = _mayor()
    cropped = _cmd(
        client,
        "CropOccupiedWriteIns",
        {
            "book": book,
            "wire": _wire("mayor:write-in"),
            "png_base64": base64.b64encode(_ink(book)).decode(),
        },
    )
    cid = cropped.json()["crops"][0]["id"]
    split = _cmd(
        client,
        "RecordWriteInMarks",
        {
            "crop_id": cid,
            "registered": ["write-in-pat", "write-in-lee"],
            "marks": [
                {"actor_id": "a", "choice": "write-in-pat"},
                {"actor_id": "b", "choice": NOT_ON_LIST},
            ],
        },
    )
    assert split.status_code == 409
    assert inner.sent[-1]["payload"]["kind"] == "disagreement"
    assert cid not in str(inner.sent[-1]["payload"])
    names = [c["name"] for c in obs.counts]
    assert "send.NotificationDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert cid not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_writein_disagreement_query_meter_omits_crop_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    book = _mayor()
    cropped = _cmd(
        client,
        "CropOccupiedWriteIns",
        {
            "book": book,
            "wire": _wire("mayor:write-in"),
            "png_base64": base64.b64encode(_ink(book)).decode(),
        },
    )
    cid = cropped.json()["crops"][0]["id"]
    _cmd(
        client,
        "RecordWriteInMarks",
        {
            "crop_id": cid,
            "registered": ["write-in-pat", "write-in-lee"],
            "marks": [
                {"actor_id": "a", "choice": "write-in-pat"},
                {"actor_id": "b", "choice": NOT_ON_LIST},
            ],
        },
    )
    r = client.get("/queries/WriteInDisagreement", params={"id": cid})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.WriteInDisagreement" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert cid not in blob
    missing = client.get("/queries/WriteInDisagreement", params={"id": "no-such"})
    assert missing.status_code == 404
    err_names = [c["name"] for c in obs.counts]
    assert "query.WriteInDisagreement.error" in err_names
    blob2 = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "no-such" not in blob2
