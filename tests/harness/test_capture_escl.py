"""eSCL/AirScan pulls PNG. Device XML stays off the CQRS wire."""

from __future__ import annotations

from io import BytesIO
from urllib.request import Request

from PIL import Image

from escl import (
    EsclImagingDriver,
    parse_capabilities,
    preferred_document_format,
    scan_settings_xml,
    to_png,
)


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


def test_jpeg_becomes_png() -> None:
    buf = BytesIO()
    Image.new("RGB", (8, 8), (12, 12, 12)).save(buf, format="JPEG")
    png = to_png(buf.getvalue(), "image/jpeg")
    assert png.startswith(b"\x89PNG")


def test_escl_emit_image_png() -> None:
    png = _png()

    def opener(req: Request, timeout: float = 0):
        url = req.full_url
        if url.endswith("/eSCL/ScannerCapabilities"):
            return _Resp(CAPS_XML, {"Content-Type": "text/xml"})
        if url.endswith("/eSCL/ScanJobs"):
            return _Resp(b"", {"Location": "http://scanner.test/eSCL/ScanJobs/1"})
        if url.endswith("/NextDocument"):
            return _Resp(png, {"Content-Type": "image/png"})
        raise AssertionError(url)

    drv = EsclImagingDriver(
        "http://scanner.test", device_id="airscan-1", opener=opener
    )
    cap = drv.emit_image()
    assert cap["@type"] == "ZTE.ImageCapture"
    assert cap["content_type"] == "image/png"
    assert cap["device_id"] == "airscan-1"
    assert "total" not in cap
    assert drv.store.get(cap["png_sha256"]).startswith(b"\x89PNG")
