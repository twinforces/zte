"""Box / card inventory from committed sheets. No scanner contest totals."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png
from observability import MemoryObservabilityDriver

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_inventory", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict, actor: str = "gov"):
    return client.post(
        f"/commands/{name}",
        json={"meta": {"actor_key_id": actor}, "body": body},
    )


def _book(code: str, marked: set[str] | None = None):
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": code,
        "title": "Inventory Town 2026",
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
    png = paint_book_png(book, marked or {"dan"})
    return book, png


def test_card_inventory_groups_tote_station_and_us() -> None:
    client = TestClient(_create_app()())
    empty = client.get("/queries/CardInventory")
    assert empty.status_code == 200
    assert "no-store" in empty.headers.get("cache-control", "").lower()
    body = empty.json()["body"]
    assert body["@type"] == "ZTE.CardInventory"
    assert body["boxes"] == []
    assert body["sheet_count"] == 0

    u1 = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeee0001"
    u2 = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeee0002"
    book1, png1 = _book(u1)
    book2, png2 = _book(u2)
    sha1 = client.put("/objects", content=png1).json()["png_sha256"]
    sha2 = client.put("/objects", content=png2).json()["png_sha256"]
    a = _cmd(
        client,
        "CommitImagePair",
        {
            "pair_id": u1,
            "png_sha256_a": sha1,
            "png_sha256_b": sha1,
            "book": book1,
            "container_id": "tote-7",
            "device_id": "scanstation-3",
            "scan_pass": "1",
            "vote_for": {"mayor": 1},
        },
    )
    assert a.status_code == 200, a.text
    assert a.json()["body"]["container_id"] == "tote-7"
    b = _cmd(
        client,
        "CommitImagePair",
        {
            "pair_id": u2,
            "png_sha256_a": sha2,
            "png_sha256_b": sha2,
            "book": book2,
            "container_id": "tote-7",
            "device_id": "scanstation-3",
            "scan_pass": "1",
            "vote_for": {"mayor": 1},
        },
    )
    assert b.status_code == 200, b.text
    inv = client.get("/queries/CardInventory").json()["body"]
    assert inv["sheet_count"] == 2
    assert inv["box_count"] == 1
    box = inv["boxes"][0]
    assert box["container_id"] == "tote-7"
    assert box["device_id"] == "scanstation-3"
    assert box["scan_pass"] == "1"
    assert box["sheet_count"] == 2
    assert u1 in box["printed_codes"]
    assert u2 in box["printed_codes"]
    blob = str(inv).lower()
    assert "cvr" not in blob
    assert "contest total" not in blob
    one = client.get("/queries/CardInventory", params={"id": "tote-7"}).json()["body"]
    assert one["sheet_count"] == 2
    miss = client.get("/queries/CardInventory", params={"id": "missing-tote"}).json()["body"]
    assert miss["boxes"] == []


def test_card_inventory_query_meter_omits_tote() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    tote = "tote-should-not-appear"
    r = client.get("/queries/CardInventory", params={"id": tote})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.CardInventory" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert tote not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]
