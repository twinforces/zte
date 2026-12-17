"""TWAIN Direct pulls PNG. Device JSON stays off the CQRS command names."""

from __future__ import annotations

import importlib.util
import json
from io import BytesIO
from pathlib import Path
from urllib.request import Request

from fastapi.testclient import TestClient

from PIL import Image

from hopper import observe_imaging
from observability import MemoryObservabilityDriver
from twain import TwainDirectImagingDriver, parse_info, session_command


INFO = {
    "name": "Example TWAIN MFP",
    "document_formats": ["image/png", "image/jpeg"],
    "input_sources": ["Platen", "Feeder"],
    "x_resolutions": [300],
}


def _png() -> bytes:
    buf = BytesIO()
    Image.new("L", (16, 16), 200).save(buf, format="PNG")
    return buf.getvalue()


class _Resp:
    def __init__(self, body: bytes, headers: dict | None = None):
        self._body = body
        self.headers = headers or {}

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        return None


def _opener(png: bytes):
    def opener(req: Request, timeout: float = 0):
        url = req.full_url
        method = req.get_method()
        if url.endswith("/privet/info"):
            return _Resp(
                json.dumps(INFO).encode("utf-8"),
                {"Content-Type": "application/json"},
            )
        if url.endswith("/privet/twaindirect/session") and method == "POST":
            body = json.loads(req.data.decode("utf-8") if req.data else "{}")
            method_name = body.get("method")
            if method_name == "createSession":
                doc = {
                    "results": {
                        "session": {"sessionId": "s-secret", "state": "ready"}
                    }
                }
            elif method_name == "startCapturing":
                doc = {"results": {"imageBlockUrl": "/blocks/1"}}
            elif method_name == "closeSession":
                doc = {"results": {"success": True}}
            else:
                raise AssertionError(body)
            return _Resp(
                json.dumps(doc).encode("utf-8"),
                {"Content-Type": "application/json"},
            )
        if url.endswith("/blocks/1"):
            return _Resp(png, {"Content-Type": "image/png"})
        raise AssertionError((method, url))

    return opener


def test_info_has_no_totals() -> None:
    caps = parse_info(INFO)
    assert caps["make_and_model"] == "Example TWAIN MFP"
    assert caps["has_totals"] is False
    assert 300 in caps["x_resolutions"]


def test_info_rejects_totals() -> None:
    try:
        parse_info({"name": "bad", "has_totals": True})
    except ValueError as e:
        assert "totals" in str(e)
    else:
        raise AssertionError("expected totals reject")


def test_session_command_is_json_object() -> None:
    raw = session_command("createSession")
    doc = json.loads(raw)
    assert doc["kind"] == "twainlocalscanner"
    assert doc["method"] == "createSession"
    assert "commandId" in doc


def test_twain_capabilities_meter_omits_device_id() -> None:
    obs = MemoryObservabilityDriver()
    inner = TwainDirectImagingDriver(
        "http://scanner.test",
        device_id="twain-secret",
        opener=_opener(_png()),
    )
    drv = observe_imaging(inner, obs)
    caps = drv.capabilities()
    assert caps["has_totals"] is False
    names = [c["name"] for c in obs.counts]
    assert names == ["capabilities.ImagingDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "twain-secret" not in blob
    assert "scanner.test" not in blob
    assert "Example TWAIN MFP" not in blob


def test_twain_emit_image_png() -> None:
    png = _png()
    drv = TwainDirectImagingDriver(
        "http://scanner.test",
        device_id="twain-1",
        opener=_opener(png),
    )
    cap = drv.emit_image()
    assert cap["@type"] == "ZTE.ImageCapture"
    assert cap["content_type"] == "image/png"
    assert cap["device_id"] == "twain-1"
    assert "total" not in cap
    assert drv.store.get(cap["png_sha256"]).startswith(b"\x89PNG")


def test_twain_scan_png_is_on_the_app_object_store() -> None:
    png = _png()
    spec = importlib.util.spec_from_file_location(
        "zte_capture_app_twain",
        Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py",
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    twain = TwainDirectImagingDriver(
        "http://scanner.test", opener=_opener(png)
    )
    client = TestClient(mod.create_app(twain=twain))
    r = client.post(
        "/commands/ScanNext", json={"body": {"source": "twain", "scanner_role": "a"}}
    )
    assert r.status_code == 200, r.text
    sha = r.json()["body"]["png_sha256"]
    blob = client.get(f"/objects/{sha}")
    assert blob.status_code == 200
    assert blob.content.startswith(b"\x89PNG")
    h = TestClient(mod.create_app()).get("/health").json()
    assert h["imaging"] == "lab-hopper"
