"""IPP Scan pulls PNG. Device application/ipp stays off the CQRS command names."""

from __future__ import annotations

import importlib.util
import struct
from io import BytesIO
from pathlib import Path
from urllib.request import Request

from fastapi.testclient import TestClient

from PIL import Image

from hopper import observe_imaging
from ipp_scan import (
    OP_CANCEL_JOB,
    OP_CREATE_JOB,
    OP_GET_NEXT_DOCUMENT_DATA,
    OP_GET_PRINTER_ATTRIBUTES,
    STATUS_OK,
    TAG_INTEGER,
    TAG_KEYWORD,
    TAG_MIME,
    TAG_NAME,
    TAG_PRINTER,
    TAG_URI,
    IppScanImagingDriver,
    encode_ipp,
    parse_ipp,
    parse_printer_attributes,
)
from observability import MemoryObservabilityDriver


def _png() -> bytes:
    buf = BytesIO()
    Image.new("L", (16, 16), 200).save(buf, format="PNG")
    return buf.getvalue()


class _Resp:
    def __init__(self, body: bytes, headers: dict | None = None):
        self._body = body
        self.headers = headers or {"Content-Type": "application/ipp"}

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        return None


def _printer_attrs() -> bytes:
    return encode_ipp(
        STATUS_OK,
        1,
        [
            (TAG_NAME, "printer-make-and-model", b"Example IPP MFP"),
            (TAG_MIME, "document-format-supported", b"image/png"),
            (TAG_MIME, "document-format-supported", b"image/jpeg"),
            (TAG_KEYWORD, "input-source-supported", b"platen"),
            (TAG_KEYWORD, "input-source-supported", b"adf"),
            (TAG_INTEGER, "printer-resolution-supported", (300).to_bytes(4, "big")),
        ],
        group=TAG_PRINTER,
    )


def _opener(png: bytes):
    def opener(req: Request, timeout: float = 0):
        assert req.get_header("Content-type") == "application/ipp"
        raw = req.data or b""
        op = struct.unpack(">H", raw[2:4])[0]
        if op == OP_GET_PRINTER_ATTRIBUTES:
            return _Resp(_printer_attrs())
        if op == OP_CREATE_JOB:
            return _Resp(
                encode_ipp(
                    STATUS_OK,
                    2,
                    [
                        (TAG_INTEGER, "job-id", (7).to_bytes(4, "big")),
                        (TAG_URI, "job-uri", b"ipp://scanner.test/jobs/7"),
                    ],
                )
            )
        if op == OP_GET_NEXT_DOCUMENT_DATA:
            return _Resp(encode_ipp(STATUS_OK, 3, []) + png)
        if op == OP_CANCEL_JOB:
            return _Resp(encode_ipp(STATUS_OK, 4, []))
        raise AssertionError(op)

    return opener


def test_parse_printer_attributes_has_no_totals() -> None:
    _status, _rid, attrs, _data = parse_ipp(_printer_attrs())
    caps = parse_printer_attributes(attrs)
    assert caps["make_and_model"] == "Example IPP MFP"
    assert caps["has_totals"] is False
    assert 300 in caps["x_resolutions"]
    assert "Platen" in caps["input_sources"]
    assert "Feeder" in caps["input_sources"]


def test_parse_printer_attributes_rejects_totals() -> None:
    try:
        parse_printer_attributes({"has_totals": ["true"]})
    except ValueError as e:
        assert "totals" in str(e)
    else:
        raise AssertionError("expected totals reject")


def test_ipp_binary_is_not_xml() -> None:
    raw = encode_ipp(OP_GET_PRINTER_ATTRIBUTES, 1, [])
    assert not raw.startswith(b"<")
    assert raw[:2] == b"\x02\x00"


def test_ipp_capabilities_meter_omits_device_id() -> None:
    obs = MemoryObservabilityDriver()
    inner = IppScanImagingDriver(
        "http://scanner.test/ipp/scan",
        device_id="ipp-secret",
        opener=_opener(_png()),
    )
    drv = observe_imaging(inner, obs)
    caps = drv.capabilities()
    assert caps["has_totals"] is False
    names = [c["name"] for c in obs.counts]
    assert names == ["capabilities.ImagingDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "ipp-secret" not in blob
    assert "scanner.test" not in blob
    assert "Example IPP MFP" not in blob


def test_ipp_emit_image_png() -> None:
    png = _png()
    drv = IppScanImagingDriver(
        "http://scanner.test/ipp/scan",
        device_id="ipp-1",
        opener=_opener(png),
    )
    cap = drv.emit_image()
    assert cap["@type"] == "ZTE.ImageCapture"
    assert cap["content_type"] == "image/png"
    assert cap["device_id"] == "ipp-1"
    assert "total" not in cap
    assert drv.store.get(cap["png_sha256"]).startswith(b"\x89PNG")


def test_ipp_scan_png_is_on_the_app_object_store() -> None:
    png = _png()
    spec = importlib.util.spec_from_file_location(
        "zte_capture_app_ipp",
        Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py",
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ipp = IppScanImagingDriver(
        "http://scanner.test/ipp/scan", opener=_opener(png)
    )
    client = TestClient(mod.create_app(ipp=ipp))
    r = client.post(
        "/commands/ScanNext", json={"body": {"source": "ipp", "scanner_role": "a"}}
    )
    assert r.status_code == 200, r.text
    sha = r.json()["body"]["png_sha256"]
    blob = client.get(f"/objects/{sha}")
    assert blob.status_code == 200
    assert blob.content.startswith(b"\x89PNG")
    h = TestClient(mod.create_app()).get("/health").json()
    assert h["imaging"] == "lab-hopper"
