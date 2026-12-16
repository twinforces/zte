"""Public bulletin board is a copy of counts, not the ledger."""

from __future__ import annotations

import json
from email.message import Message
from io import BytesIO
from urllib.error import HTTPError
from urllib.request import Request

from fastapi.testclient import TestClient

from app import create_app
from board import MemoryBulletinBoard, ObservedBulletinBoard, bulletin_doc_id, observe_board
from http_helpers import commit_register
from observability import MemoryObservabilityDriver
from opensearch_board import OpenSearchBulletinBoard


def test_observe_board_is_idempotent() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryBulletinBoard()
    once = observe_board(inner, obs)
    assert observe_board(once, obs) is once


def test_observed_bulletin_publish_error_omits_doc_id() -> None:
    class _Boom:
        def publish(self, doc: dict) -> None:
            raise RuntimeError("opensearch down")

    obs = MemoryObservabilityDriver()
    bb = ObservedBulletinBoard(_Boom(), obs)
    try:
        bb.publish(
            {
                "@type": "ZTE.PublishedImageSet",
                "image_set_id": "set-secret",
            }
        )
        raise AssertionError("expected boom")
    except RuntimeError:
        pass
    names = [c["name"] for c in obs.counts]
    assert "publish.BulletinBoardDriver" in names
    assert "publish.BulletinBoardDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_bulletin_meters_without_ids() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryBulletinBoard()
    bb = ObservedBulletinBoard(inner, obs)
    bb.publish(
        {
            "@type": "ZTE.PublishedImageSet",
            "as_of": "2026-12-16T00:00:00Z",
            "image_set_id": "set-secret",
            "sheets": [],
        }
    )
    got = bb.latest("ZTE.PublishedImageSet")
    assert got["image_set_id"] == "set-secret"
    names = [c["name"] for c in obs.counts]
    assert names == ["publish.BulletinBoardDriver", "latest.BulletinBoardDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "set-secret" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_memory_board_refuses_pii_types() -> None:
    bb = MemoryBulletinBoard()
    try:
        bb.publish({"@type": "ZTE.PersonalViewAck", "as_of": "x"})
        raise AssertionError("pii type")
    except ValueError:
        pass
    bb.publish(
        {
            "@type": "ZTE.PublishedImageSet",
            "as_of": "2026-12-16T00:00:00Z",
            "image_set_id": "set-1",
            "sheets": [],
        }
    )
    assert bb.latest("ZTE.PublishedImageSet")["image_set_id"] == "set-1"


def test_two_image_sets_do_not_clobber() -> None:
    bb = MemoryBulletinBoard()
    for sid in ("set-a", "set-b"):
        bb.publish(
            {
                "@type": "ZTE.OccupancyWires",
                "image_set_id": sid,
                "wires": [],
                "wires_sha256": "a" * 64,
                "as_of": "2026-12-16T00:00:00Z",
            }
        )
    assert bb.latest("ZTE.OccupancyWires")["image_set_id"] == "set-b"
    assert bb.get(bulletin_doc_id({"@type": "ZTE.OccupancyWires", "image_set_id": "set-a"}))[
        "image_set_id"
    ] == "set-a"
    assert bulletin_doc_id({"@type": "ZTE.OccupancyWires", "image_set_id": "set-a"}) == (
        "occupancy-wires:set-a"
    )


def test_two_virtual_shuffles_do_not_clobber() -> None:
    bb = MemoryBulletinBoard()
    for cid in ("cpp", "go"):
        bb.publish(
            {
                "@type": "ZTE.VirtualShuffle",
                "image_set_id": "set-1",
                "counter_id": cid,
                "seed": cid,
                "order": [cid],
                "order_sha256": "a" * 64,
            }
        )
    assert bb.latest("ZTE.VirtualShuffle")["counter_id"] == "go"
    cpp = {"@type": "ZTE.VirtualShuffle", "image_set_id": "set-1", "counter_id": "cpp"}
    assert bulletin_doc_id(cpp) == "virtual-shuffle:set-1:cpp"
    assert bb.get(bulletin_doc_id(cpp))["counter_id"] == "cpp"


def test_two_rla_discrepancies_do_not_clobber() -> None:
    bb = MemoryBulletinBoard()
    for u in ("U-1", "U-2"):
        bb.publish(
            {
                "@type": "ZTE.RLADiscrepancy",
                "sample_id": "samp-1",
                "ballot_id": u,
                "summary": u,
                "detected_at": "2026-12-16T00:00:00Z",
            }
        )
    assert bb.latest("ZTE.RLADiscrepancy")["ballot_id"] == "U-2"
    first = {
        "@type": "ZTE.RLADiscrepancy",
        "sample_id": "samp-1",
        "ballot_id": "U-1",
    }
    assert bulletin_doc_id(first) == "rla-discrepancy:samp-1:U-1"
    assert bb.get(bulletin_doc_id(first))["ballot_id"] == "U-1"


def test_two_mulligans_do_not_clobber() -> None:
    bb = MemoryBulletinBoard()
    first = {
        "@type": "ZTE.Mulligan",
        "image_set_id": "set-1",
        "reason": "first",
        "recorded_at": "2026-12-16T00:00:00Z",
    }
    second = {
        "@type": "ZTE.Mulligan",
        "image_set_id": "set-1",
        "reason": "second",
        "recorded_at": "2026-12-16T00:01:00Z",
    }
    bb.publish(first)
    bb.publish(second)
    assert bb.latest("ZTE.Mulligan")["reason"] == "second"
    assert bulletin_doc_id(first) == "mulligan:set-1:2026-12-16T00:00:00Z"
    assert bb.get(bulletin_doc_id(first))["reason"] == "first"


def test_register_publishes_name_frequencies() -> None:
    bb = MemoryBulletinBoard()
    client = TestClient(create_app(":memory:", bulletin=bb))
    commit_register(client, "Ada", "Lovelace")
    last = bb.latest("ZTE.LastNameFrequencyReport")
    first = bb.latest("ZTE.FirstNameFrequencyReport")
    agg = bb.latest("ZTE.PublicAggregates")
    assert last is not None
    assert last["rows"] == [{"lastname": "Lovelace", "count": 1}]
    assert first is not None
    assert first["rows"] == [{"firstname": "Ada", "count": 1}]
    assert agg is not None
    assert agg["active_count"] == 1
    assert agg["removed_count"] == 0
    assert "Lovelace" not in str(agg.get("note", ""))


class _Resp:
    def __init__(self, body: bytes, status: int = 200):
        self._body = body
        self.status = status

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_opensearch_board_puts_json_docs() -> None:
    store: dict[str, bytes] = {}

    def opener(req: Request, timeout: float = 0):
        url = req.full_url
        method = req.get_method()
        if url.endswith("/zte-bulletin") and method == "GET":
            raise HTTPError(url, 404, "missing", Message(), BytesIO())
        if url.endswith("/zte-bulletin") and method == "PUT":
            return _Resp(b"{}")
        if "/_doc/" in url and method == "PUT":
            store[url] = req.data or b""
            return _Resp(b"{}")
        if "/_doc/" in url and method == "GET":
            raw = store.get(url)
            if not raw:
                raise HTTPError(url, 404, "missing", Message(), BytesIO())
            src = json.loads(raw.decode())
            return _Resp(json.dumps({"found": True, "_source": src}).encode())
        raise AssertionError((method, url))

    bb = OpenSearchBulletinBoard("http://opensearch.test", opener=opener)
    bb.publish(
        {
            "@type": "ZTE.LastNameFrequencyReport",
            "as_of": "2026-12-16T00:00:00Z",
            "rows": [{"lastname": "Lovelace", "count": 1}],
        }
    )
    got = bb.latest("ZTE.LastNameFrequencyReport")
    assert got is not None
    assert got["rows"][0]["lastname"] == "Lovelace"
    assert b"Lovelace" in next(iter(store.values()))
