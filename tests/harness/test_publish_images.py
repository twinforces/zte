"""PublishImages puts canonical PNGs on the bulletin. Camera originals stay off."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from board import MemoryBulletinBoard
from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import HEIGHT, layout_ballot, paint_book_png

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_publish", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _book(marked: set[str] | None = None):
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
        "title": "Publish Town 2026",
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


def _margin_ink(png: bytes) -> bytes:
    im = Image.open(BytesIO(png)).convert("L")
    im.putpixel((10, HEIGHT // 2), 0)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _commit(client: TestClient, book: dict, png: bytes) -> dict:
    a = client.put("/objects", content=png).json()["png_sha256"]
    b = client.put("/objects", content=png).json()["png_sha256"]
    r = client.post(
        "/commands/CommitImagePair",
        json={
            "body": {
                "png_sha256_a": a,
                "png_sha256_b": b,
                "book": book,
                "vote_for": {"mayor": 1},
            }
        },
    )
    assert r.status_code == 200, r.text
    return r.json()


def test_publish_images_exposes_cleaned_not_original() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(_capture_create_app()(bulletin=bb))
    book, marked = _book({"dan"})
    marked = _margin_ink(marked)
    empty = client.post("/commands/PublishImages", json={"body": {}})
    assert empty.status_code == 409
    assert empty.json()["code"] == "nothing_to_publish"
    out = _commit(client, book, marked)
    orig = out["body"]["png_sha256"]
    cleaned = out["substitution"]["cleaned_png_sha256"]
    assert orig != cleaned
    assert client.get(f"/public/objects/{cleaned}").status_code == 404
    pub = client.post(
        "/commands/PublishImages",
        json={"body": {"image_set_id": "set-pub"}},
    )
    assert pub.status_code == 200, pub.text
    doc = pub.json()["body"]
    assert doc["@type"] == "ZTE.PublishedImageSet"
    assert doc["sheets"][0]["cleaned_png_sha256"] == cleaned
    assert doc["sheets"][0]["original_png_sha256"] == orig
    listed = bb.latest("ZTE.PublishedImageSet")
    assert listed is not None
    assert listed["image_set_id"] == "set-pub"
    q = client.get("/queries/PublishedImageSet", params={"id": "set-pub"})
    assert q.status_code == 200
    assert q.json()["body"]["image_set_id"] == "set-pub"
    latest = client.get("/queries/PublishedImageSet")
    assert latest.status_code == 200
    assert latest.json()["body"]["image_set_id"] == "set-pub"
    missing = client.get("/queries/PublishedImageSet", params={"id": "no-such"})
    assert missing.status_code == 404
    assert b"PNG" in client.get(f"/public/objects/{cleaned}").content[:8]
    hidden = client.get(f"/public/objects/{orig}")
    assert hidden.status_code == 404
    assert hidden.json()["code"] == "not_public"
    lab = client.get(f"/objects/{orig}")
    assert lab.status_code == 200


def test_publish_images_bus_omits_set_id() -> None:
    from bus import MemoryBusDriver
    from observability import MemoryObservabilityDriver

    obs = MemoryObservabilityDriver()
    inner = MemoryBusDriver()
    client = TestClient(
        _capture_create_app()(observability=obs, bus_driver=inner)
    )
    book, marked = _book({"dan"})
    _commit(client, book, marked)
    pub = client.post(
        "/commands/PublishImages",
        json={"body": {"image_set_id": "set-secret"}},
    )
    assert pub.status_code == 200
    streams = [m["stream"] for m in inner.messages]
    assert "zte:image-set-ready" in streams
    assert "zte:counter-jobs" in streams
    jobs = [m for m in inner.messages if m["stream"] == "zte:counter-jobs"]
    assert jobs[-1]["payload"]["kind"] == "count"
    assert "set-secret" in str(jobs[-1]["payload"])
    names = [c["name"] for c in obs.counts]
    assert "publish.BusDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]
    h = TestClient(_capture_create_app()()).get("/health").json()
    assert h["bus"] == "NullBusDriver"


def test_publish_images_bus_failure_does_not_unwind() -> None:
    class _Boom:
        def publish(self, stream: str, payload: dict) -> None:
            raise RuntimeError("bus down")

    client = TestClient(_capture_create_app()(bus_driver=_Boom()))
    book, marked = _book({"dan"})
    _commit(client, book, marked)
    pub = client.post(
        "/commands/PublishImages",
        json={"body": {"image_set_id": "set-secret"}},
    )
    assert pub.status_code == 200
    assert pub.json()["body"]["image_set_id"] == "set-secret"


def test_record_image_substitution_is_idempotent() -> None:
    client = TestClient(_capture_create_app()())
    book, marked = _book({"ada"})
    out = _commit(client, book, marked)
    sub = out["substitution"]
    r = client.post(
        "/commands/RecordImageSubstitution",
        json={
            "body": {
                "original_png_sha256": sub["original_png_sha256"],
                "cleaned_png_sha256": sub["cleaned_png_sha256"],
            }
        },
    )
    assert r.status_code == 200
    assert r.json()["body"]["cleaned_png_sha256"] == sub["cleaned_png_sha256"]
    listed = client.get("/queries/ImageSet").json()["body"]["substitutions"]
    n = len(listed)
    r2 = client.post(
        "/commands/RecordImageSubstitution",
        json={
            "body": {
                "original_png_sha256": sub["original_png_sha256"],
                "cleaned_png_sha256": sub["cleaned_png_sha256"],
            }
        },
    )
    assert r2.status_code == 200
    listed2 = client.get("/queries/ImageSet").json()["body"]["substitutions"]
    assert len(listed2) == n
