"""eSCL/AirScan pulls PNG. Device XML stays off the CQRS wire."""

from __future__ import annotations

import importlib.util
from email.message import Message
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request

from fastapi.testclient import TestClient

from PIL import Image

from escl import (
    EsclImagingDriver,
    job_uris_from_status,
    parse_capabilities,
    preferred_document_format,
    scan_settings_xml,
    to_png,
)
from hopper import observe_imaging
from observability import MemoryObservabilityDriver


CAPS_XML = b"""<?xml version="1.0"?>
<scan:ScannerCapabilities xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03"
 xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm">
  <pwg:Version>2.63</pwg:Version>
  <pwg:MakeAndModel>Example MFP</pwg:MakeAndModel>
  <scan:Platen>
    <scan:PlatenInputCaps>
      <scan:MaxWidth>2550</scan:MaxWidth>
      <scan:SettingProfiles>
        <scan:SettingProfile>
          <scan:ColorModes>
            <scan:ColorMode>Grayscale8</scan:ColorMode>
          </scan:ColorModes>
          <scan:DocumentFormats>
            <pwg:DocumentFormat>image/png</pwg:DocumentFormat>
            <scan:DocumentFormatExt>image/jpeg</scan:DocumentFormatExt>
          </scan:DocumentFormats>
          <scan:SupportedResolutions>
            <scan:DiscreteResolutions>
              <scan:DiscreteResolution>
                <scan:XResolution>300</scan:XResolution>
                <scan:YResolution>300</scan:YResolution>
              </scan:DiscreteResolution>
            </scan:DiscreteResolutions>
          </scan:SupportedResolutions>
        </scan:SettingProfile>
      </scan:SettingProfiles>
    </scan:PlatenInputCaps>
  </scan:Platen>
  <scan:Adf>
    <scan:AdfSimplexInputCaps>
      <scan:MinWidth>1</scan:MinWidth>
    </scan:AdfSimplexInputCaps>
  </scan:Adf>
</scan:ScannerCapabilities>
"""

STATUS_IDLE = (
    b'<?xml version="1.0"?>'
    b'<scan:ScannerStatus xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03"'
    b' xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm">'
    b"<pwg:State>Idle</pwg:State></scan:ScannerStatus>"
)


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


def test_capabilities_have_no_totals() -> None:
    caps = parse_capabilities(CAPS_XML)
    assert caps["make_and_model"] == "Example MFP"
    assert "image/png" in caps["document_formats"] or caps["document_formats"]
    assert caps["has_totals"] is False
    assert 300 in caps["x_resolutions"]
    assert "Platen" in caps["input_sources"]
    assert "Feeder" in caps["input_sources"]
    assert preferred_document_format(caps["document_formats"]) in (
        "image/png",
        "image/jpeg",
        "application/pdf",
    )


def test_scan_settings_are_device_xml_not_cqrs() -> None:
    xml = scan_settings_xml()
    assert b"ScanSettings" in xml
    assert b"Platen" in xml
    xml_adf = scan_settings_xml(fmt="image/png", source="Feeder")
    assert b"Feeder" in xml_adf
    assert b"image/png" in xml_adf


def _base_escl_opener(png: bytes, extra=None):
    def opener(req: Request, timeout: float = 0):
        url = req.full_url
        method = req.get_method()
        if extra is not None:
            hit = extra(req)
            if hit is not None:
                return hit
        if url.endswith("/eSCL/ScannerCapabilities"):
            return _Resp(CAPS_XML, {"Content-Type": "text/xml"})
        if url.endswith("/eSCL/ScannerStatus"):
            return _Resp(STATUS_IDLE, {"Content-Type": "text/xml"})
        if url.endswith("/eSCL/ScanJobs") and method == "POST":
            return _Resp(b"", {"Location": "http://scanner.test/eSCL/ScanJobs/1"})
        if "/eSCL/ScanJobs/1" in url and method == "DELETE":
            return _Resp(b"")
        if url.endswith("/NextDocument"):
            return _Resp(png, {"Content-Type": "image/png"})
        raise AssertionError((method, url))

    return opener


def test_escl_capabilities_meter_omits_device_id() -> None:
    obs = MemoryObservabilityDriver()
    inner = EsclImagingDriver(
        "http://scanner.test",
        device_id="airscan-secret",
        opener=_base_escl_opener(_png()),
    )
    drv = observe_imaging(inner, obs)
    caps = drv.capabilities()
    assert caps["has_totals"] is False
    names = [c["name"] for c in obs.counts]
    assert names == ["capabilities.ImagingDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "airscan-secret" not in blob
    assert "scanner.test" not in blob
    assert "Example MFP" not in blob


def test_jpeg_becomes_png() -> None:
    buf = BytesIO()
    Image.new("RGB", (8, 8), (12, 12, 12)).save(buf, format="JPEG")
    png = to_png(buf.getvalue(), "image/jpeg")
    assert png.startswith(b"\x89PNG")


def test_escl_emit_image_png() -> None:
    png = _png()
    deleted = {"n": 0}

    def extra(req: Request):
        if req.get_method() == "DELETE":
            deleted["n"] += 1
            return _Resp(b"")
        return None

    drv = EsclImagingDriver(
        "http://scanner.test",
        device_id="airscan-1",
        opener=_base_escl_opener(png, extra),
    )
    cap = drv.emit_image()
    assert cap["@type"] == "ZTE.ImageCapture"
    assert cap["content_type"] == "image/png"
    assert cap["device_id"] == "airscan-1"
    assert "total" not in cap
    assert drv.store.get(cap["png_sha256"]).startswith(b"\x89PNG")
    assert deleted["n"] >= 1


def test_job_uris_from_status() -> None:
    xml = (
        b'<?xml version="1.0"?><scan:ScannerStatus '
        b'xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03" '
        b'xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm">'
        b"<scan:Jobs><scan:JobInfo>"
        b"<pwg:JobUri>/eSCL/ScanJobs/abc</pwg:JobUri>"
        b"</scan:JobInfo></scan:Jobs></scan:ScannerStatus>"
    )
    assert job_uris_from_status(xml) == ["/eSCL/ScanJobs/abc"]


def test_next_document_retries_503_and_rewrites_http_location() -> None:
    png = _png()
    hits = {"n": 0}

    def extra(req: Request):
        url = req.full_url
        if url.endswith("/NextDocument"):
            assert url.startswith("https://")
            hits["n"] += 1
            if hits["n"] < 3:
                raise HTTPError(url, 503, "busy", Message(), BytesIO())
            return _Resp(png, {"Content-Type": "image/png"})
        return None

    drv = EsclImagingDriver(
        "https://scanner.test",
        device_id="airscan-1",
        opener=_base_escl_opener(png, extra),
        timeout=30,
        retry_s=0,
    )
    cap = drv.emit_image()
    assert hits["n"] == 3
    assert cap["content_type"] == "image/png"


def test_escl_scan_png_is_on_the_app_object_store() -> None:
    png = _png()

    spec = importlib.util.spec_from_file_location(
        "zte_capture_app_store",
        Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py",
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    escl = EsclImagingDriver(
        "http://scanner.test", opener=_base_escl_opener(png), retry_s=0
    )
    client = TestClient(mod.create_app(escl=escl))
    r = client.post(
        "/commands/ScanNext", json={"body": {"source": "escl", "scanner_role": "a"}}
    )
    assert r.status_code == 200
    sha = r.json()["body"]["png_sha256"]
    blob = client.get(f"/objects/{sha}")
    assert blob.status_code == 200
    assert blob.content.startswith(b"\x89PNG")
