"""Capture CQRS HTTP: no-store GETs. Query meters omit ids."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from observability import MemoryObservabilityDriver

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_http", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def test_capture_get_is_no_store() -> None:
    client = TestClient(_capture_create_app()())
    r = client.get("/health")
    assert r.status_code == 200
    assert r.headers.get("Cache-Control") == "no-store"


def test_load_lab_hopper_command_meter_omits_digest() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    digest = "sha-should-not-appear"
    client.post(
        "/commands/LoadLabHopper",
        json={"body": {"png_sha256s": [digest]}},
    )
    names = [c["name"] for c in obs.counts]
    assert "command.LoadLabHopper" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert digest not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_publish_images_command_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    sid = "set-should-not-appear"
    client.post("/commands/PublishImages", json={"body": {"image_set_id": sid}})
    names = [c["name"] for c in obs.counts]
    assert "command.PublishImages" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sid not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_scan_next_command_meter_omits_digest() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    r = client.post("/commands/ScanNext", json={"body": {"source": "lab"}})
    assert r.status_code == 409
    names = [c["name"] for c in obs.counts]
    assert "command.ScanNext" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "lab" not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_list_captures_and_capabilities_query_meters_omit_device() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    device = "device-should-not-appear"
    client.get("/queries/ListCaptures", params={"id": device})
    client.get("/queries/ScannerCapabilities", params={"id": device})
    names = [c["name"] for c in obs.counts]
    assert "query.ListCaptures" in names
    assert "query.ScannerCapabilities" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert device not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_commit_image_pair_command_meter_omits_sha() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    sha = "sha-should-not-appear"
    client.post(
        "/commands/CommitImagePair",
        json={
            "body": {
                "png_sha256_a": sha,
                "png_sha256_b": sha,
                "book": {},
            }
        },
    )
    names = [c["name"] for c in obs.counts]
    assert "command.CommitImagePair" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sha not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_scan_disagreement_query_meter_omits_pair_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    pair = "pair-should-not-appear"
    client.get("/queries/ScanDisagreement", params={"id": pair})
    names = [c["name"] for c in obs.counts]
    assert "query.ScanDisagreement" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert pair not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_image_set_query_meter_omits_path() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    r = client.get("/queries/ImageSet")
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.ImageSet" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "/queries/ImageSet" not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_published_image_set_query_meter_omits_set_id() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    sid = "set-should-not-appear"
    client.get("/queries/PublishedImageSet", params={"id": sid})
    names = [c["name"] for c in obs.counts]
    assert "query.PublishedImageSet" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sid not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_precinct_close_query_meter_omits_path() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    r = client.get("/queries/PrecinctClose")
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.PrecinctClose" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "/queries/PrecinctClose" not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_image_substitution_query_meter_omits_sha() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    sha = "orig-sha-should-not-appear"
    client.get("/queries/ImageSubstitution", params={"id": sha})
    names = [c["name"] for c in obs.counts]
    assert "query.ImageSubstitution" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sha not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_bad_sheet_signature_query_meter_omits_ids() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    u = "bbbbbbbb-bbbb-4ccc-8ddd-ffffffffffff"
    client.get("/queries/BadSheetSignature", params={"id": u})
    names = [c["name"] for c in obs.counts]
    assert "query.BadSheetSignature" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert u not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_duplicate_sheet_event_query_meter_omits_u() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    u = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
    client.get("/queries/DuplicateSheetEvent", params={"id": u})
    names = [c["name"] for c in obs.counts]
    assert "query.DuplicateSheetEvent" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert u not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_stray_mark_event_query_meter_omits_sha() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    sha = "sha-should-not-appear"
    client.get("/queries/StrayMarkEvent", params={"id": sha})
    names = [c["name"] for c in obs.counts]
    assert "query.StrayMarkEvent" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert sha not in blob
    for c in obs.counts:
        assert "path" not in c["tags"]
        assert "id" not in c["tags"]


def test_capture_object_store_meter_omits_digest() -> None:
    png = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
        b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    r = client.put("/objects", content=png)
    assert r.status_code == 200, r.text
    digest = r.json()["png_sha256"]
    got = client.get(f"/objects/{digest}")
    assert got.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "put.ObjectStoreDriver" in names
    assert "get.ObjectStoreDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert digest not in blob

