"""Lab hopper permutes PNG feed order. Not the precinct motor."""

from __future__ import annotations

import importlib.util
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from hopper import LabHopperImagingDriver, ObservedImagingDriver, observe_imaging, permute
from observability import MemoryObservabilityDriver

_CAPTURE_APP = (
    Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"
)


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _png(label: int) -> bytes:
    im = Image.new("L", (8, 8), label)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_permute_is_deterministic_and_not_identity() -> None:
    items = ["a", "b", "c", "d", "e"]
    once = permute(items, "seed-1")
    twice = permute(items, "seed-1")
    other = permute(items, "seed-2")
    assert once == twice
    assert once != items
    assert other != once
    assert sorted(once) == sorted(items)


def test_observed_imaging_omits_digest_and_device() -> None:
    obs = MemoryObservabilityDriver()
    pages = [_png(1), _png(2)]
    inner = LabHopperImagingDriver(pages, device_id="secret-device")
    hop = observe_imaging(inner, obs)
    assert observe_imaging(hop, obs) is hop
    assert isinstance(hop, ObservedImagingDriver)
    first = hop.emit_image()
    assert first is not None
    hop.scanner_role = "b"
    second = hop.emit_image()
    assert second is not None
    assert second["scanner_role"] == "b"
    names = [c["name"] for c in obs.counts]
    assert names == ["emit_image.ImagingDriver", "emit_image.ImagingDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert first["png_sha256"] not in blob
    assert "secret-device" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_imaging_error_count_omits_device() -> None:
    obs = MemoryObservabilityDriver()
    hop = observe_imaging(
        LabHopperImagingDriver([b"not-a-png"], device_id="secret-device"),
        obs,
    )
    try:
        hop.emit_image()
        raise AssertionError("expected not png")
    except ValueError as e:
        assert "PNG" in str(e)
    names = [c["name"] for c in obs.counts]
    assert "emit_image.ImagingDriver" in names
    assert "emit_image.ImagingDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "secret-device" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_imaging_capabilities_error_omits_device() -> None:
    class _Boom:
        device_id = "secret-device"

        def capabilities(self) -> dict:
            raise RuntimeError("escl down")

    obs = MemoryObservabilityDriver()
    hop = observe_imaging(_Boom(), obs)
    try:
        hop.capabilities()
        raise AssertionError("expected boom")
    except RuntimeError:
        pass
    names = [c["name"] for c in obs.counts]
    assert "capabilities.ImagingDriver" in names
    assert "capabilities.ImagingDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "secret-device" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_capture_scan_next_times_imaging_without_ids() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_capture_create_app()(observability=obs))
    ids = []
    for n in (10, 20):
        r = client.put(
            "/objects", content=_png(n), headers={"Content-Type": "image/png"}
        )
        assert r.status_code == 200
        ids.append(r.json()["png_sha256"])
    client.post("/commands/LoadLabHopper", json={"body": {"png_sha256s": ids}})
    r = client.post("/commands/ScanNext", json={"body": {"source": "lab"}})
    assert r.status_code == 200
    digest = r.json()["body"]["png_sha256"]
    names = [c["name"] for c in obs.counts]
    assert "emit_image.ImagingDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert digest not in blob


def test_hopper_emits_png_only_no_totals() -> None:
    pages = [_png(1), _png(2), _png(3)]
    hop = LabHopperImagingDriver(pages, device_id="lab")
    order = hop.shuffle("lab-seed")
    assert len(order) == 3
    first = hop.emit_image()
    assert first is not None
    assert first["@type"] == "ZTE.ImageCapture"
    assert first["content_type"] == "image/png"
    assert "total" not in first
    assert first["png_sha256"] == order[0]
    rest = [hop.emit_image(), hop.emit_image(), hop.emit_image()]
    assert rest[-1] is None
    assert hop.remaining() == 0


def test_capture_http_shuffle_then_scan() -> None:
    client = TestClient(_capture_create_app()())
    ids = []
    for n in (10, 20, 30):
        r = client.put(
            "/objects", content=_png(n), headers={"Content-Type": "image/png"}
        )
        assert r.status_code == 200
        ids.append(r.json()["png_sha256"])
    loaded = client.post(
        "/commands/LoadLabHopper",
        json={"body": {"png_sha256s": ids}},
    )
    assert loaded.json()["count"] == 3
    shuf = client.post(
        "/commands/ShuffleLabHopper",
        json={"body": {"seed": "unit"}},
    )
    order = shuf.json()["order"]
    assert len(order) == 3
    scanned = []
    for _ in range(3):
        r = client.post("/commands/ScanNext", json={"body": {"source": "lab"}})
        assert r.status_code == 200
        cap = r.json()["body"]
        scanned.append(cap["png_sha256"])
        assert cap["content_type"] == "image/png"
    assert scanned == order
    empty = client.post("/commands/ScanNext", json={"body": {"source": "lab"}})
    assert empty.status_code == 409
    listed = client.get("/queries/ListCaptures").json()["body"]["captures"]
    assert [c["png_sha256"] for c in listed] == order
    caps = client.get("/queries/ScannerCapabilities").json()["body"]
    assert caps["has_totals"] is False
    assert client.get("/health").json()["imaging"] == "lab-hopper"
