"""eSCL / AirScan ImagingDriver. Device HTTP+XML; stored object is PNG."""

from __future__ import annotations

import io
import os
import ssl
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, urlunparse
from urllib.request import Request, urlopen

from object_store import MemoryObjectStore, sha256_hex

# Mopria / PWG namespaces seen on AirScan MFPs.
NS = {
    "scan": "http://schemas.hp.com/imaging/escl/2011/05/03",
    "pwg": "http://www.pwg.org/schemas/2010/12/sm",
}

ScanOpener = Callable[..., object]


def lab_urlopen(req: Request, timeout: float = 60.0):
    """Home MFPs often present a self-signed AirScan cert. Lab default skips verify."""
    kw: dict = {"timeout": timeout}
    if os.environ.get("ZTE_ESCL_INSECURE", "1") == "1":
        kw["context"] = ssl._create_unverified_context()
    return urlopen(req, **kw)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _local(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def parse_capabilities(xml_bytes: bytes) -> dict:
    """Make, formats, sources, resolutions. Never contest totals."""
    root = ET.fromstring(xml_bytes)
    texts: dict[str, list[str]] = {}
    for el in root.iter():
        name = _local(el.tag)
        if el.text and el.text.strip():
            texts.setdefault(name, []).append(el.text.strip())
    make = (texts.get("MakeAndModel") or texts.get("ScannerName") or [""])[0]
    formats = texts.get("DocumentFormat") or texts.get("DocumentFormatExt") or []
    tags = {_local(el.tag) for el in root.iter()}
    sources: list[str] = []
    if "Platen" in tags:
        sources.append("Platen")
    if any(t.startswith("Adf") for t in tags):
        sources.append("Feeder")
    sources.extend(texts.get("InputSource") or [])
    xres = [int(x) for x in texts.get("XResolution", []) if x.isdigit()]
    return {
        "@type": "ZTE.ScannerCapabilities",
        "make_and_model": make,
        "document_formats": formats,
        "input_sources": sources,
        "x_resolutions": xres,
        "has_totals": False,
    }


def job_uris_from_status(xml_bytes: bytes) -> list[str]:
    root = ET.fromstring(xml_bytes)
    uris: list[str] = []
    for el in root.iter():
        if _local(el.tag) in ("JobUri", "JobURI") and (el.text or "").strip():
            uris.append(el.text.strip())
    return uris


def preferred_document_format(formats: list[str]) -> str:
    lower = [f.lower() for f in formats]
    if "image/png" in lower:
        return "image/png"
    if "image/jpeg" in lower or "image/jpg" in lower:
        return "image/jpeg"
    if formats:
        return formats[0]
    return "image/jpeg"


def scan_settings_xml(
    *, dpi: int = 300, fmt: str = "image/jpeg", source: str = "Platen"
) -> bytes:
    """Job ticket for a letter ADF page. XML lives on the device, not CQRS."""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<scan:ScanSettings xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03"'
        ' xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm">'
        "<pwg:Version>2.6</pwg:Version>"
        "<scan:Intent>Document</scan:Intent>"
        f"<pwg:InputSource>{source}</pwg:InputSource>"
        f"<scan:DocumentFormatExt>{fmt}</scan:DocumentFormatExt>"
        "<pwg:DocumentFormat>"
        f"{fmt}"
        "</pwg:DocumentFormat>"
        "<scan:ColorMode>Grayscale8</scan:ColorMode>"
        f"<scan:XResolution>{dpi}</scan:XResolution>"
        f"<scan:YResolution>{dpi}</scan:YResolution>"
        "</scan:ScanSettings>"
    ).encode("utf-8")


def to_png(data: bytes, content_type: str) -> bytes:
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct in ("image/png", "") and data.startswith(b"\x89PNG"):
        return data
    from PIL import Image

    im = Image.open(io.BytesIO(data))
    if im.mode not in ("L", "RGB"):
        im = im.convert("L")
    buf = io.BytesIO()
    im.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()


class EsclImagingDriver:
    """Pull one ADF page. If the box adds a tally URL, do not call it."""

    def __init__(
        self,
        base_url: str,
        *,
        device_id: str | None = None,
        opener: ScanOpener | None = None,
        store: MemoryObjectStore | None = None,
        scanner_role: str = "a",
        pair_id: str = "escl-pair",
        timeout: float = 180.0,
        retry_s: float = 1.5,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.device_id = device_id or self.base_url
        self._open = opener or lab_urlopen
        self.store = store or MemoryObjectStore()
        self.scanner_role = scanner_role
        self.pair_id = pair_id
        self.timeout = timeout
        self.retry_s = retry_s

    def _url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            parsed = urlparse(path)
            base = urlparse(self.base_url)
            return urlunparse(
                (
                    base.scheme or parsed.scheme,
                    base.netloc or parsed.netloc,
                    parsed.path,
                    parsed.params,
                    parsed.query,
                    parsed.fragment,
                )
            )
        if not path.startswith("/"):
            path = "/" + path
        return self.base_url + path

    def _read_next_document(self, next_url: str) -> tuple[bytes, str]:
        deadline = time.monotonic() + max(float(self.timeout), 180.0)
        last: Exception | None = None
        while time.monotonic() < deadline:
            remaining = max(5.0, deadline - time.monotonic())
            doc = Request(
                next_url,
                headers={"Accept": "image/jpeg, image/png, image/*"},
            )
            try:
                with self._open(doc, timeout=remaining) as resp:
                    raw = resp.read()
                    ct = resp.headers.get("Content-Type") or "image/jpeg"
                    return raw, ct
            except HTTPError as e:
                last = e
                if e.code in (503, 409):
                    time.sleep(self.retry_s)
                    continue
                raise
            except TimeoutError as e:
                last = e
                time.sleep(self.retry_s)
                continue
            except URLError as e:
                last = e
                time.sleep(self.retry_s)
                continue
        raise RuntimeError(f"eSCL NextDocument failed: {last}") from last

    def _close_job(self, location: str) -> None:
        url = self._url(location.rstrip("/"))
        req = Request(url, method="DELETE", headers={"Accept": "text/xml"})
        try:
            with self._open(req, timeout=min(15.0, float(self.timeout))) as resp:
                _ = resp.read()
        except HTTPError as e:
            if e.code not in (200, 404):
                return
        except (URLError, TimeoutError, OSError):
            return

    def _close_stale_jobs(self) -> None:
        req = Request(
            self._url("/eSCL/ScannerStatus"),
            headers={"Accept": "text/xml, application/xml"},
        )
        try:
            with self._open(req, timeout=min(15.0, float(self.timeout))) as resp:
                xml = resp.read()
        except (HTTPError, URLError, TimeoutError, OSError):
            return
        for uri in job_uris_from_status(xml):
            self._close_job(uri)

    def capabilities(self) -> dict:
        req = Request(
            self._url("/eSCL/ScannerCapabilities"),
            headers={"Accept": "text/xml, application/xml"},
        )
        with self._open(req, timeout=self.timeout) as resp:
            body = resp.read()
        caps = parse_capabilities(body)
        caps["device_id"] = self.device_id
        return caps

    def emit_image(self) -> dict:
        caps = self.capabilities()
        fmt = preferred_document_format(caps.get("document_formats") or [])
        if fmt.lower() not in ("image/png", "image/jpeg", "image/jpg"):
            raise RuntimeError(f"scanner format {fmt} is not a still image")
        self._close_stale_jobs()
        sources = caps.get("input_sources") or []
        source = "Platen" if "Platen" in sources else (
            "Feeder" if "Feeder" in sources else "Platen"
        )
        job = Request(
            self._url("/eSCL/ScanJobs"),
            data=scan_settings_xml(fmt=fmt, source=source),
            method="POST",
            headers={"Content-Type": "text/xml"},
        )
        try:
            with self._open(job, timeout=self.timeout) as resp:
                location = resp.headers.get("Location") or ""
                _ = resp.read()
        except HTTPError as e:
            location = e.headers.get("Location") or ""
            if e.code not in (201, 202) or not location:
                raise
        if not location:
            raise RuntimeError("eSCL ScanJobs did not return Location")
        next_url = self._url(location.rstrip("/") + "/NextDocument")
        raw, ct = self._read_next_document(next_url)
        self._close_job(location)
        png = to_png(raw, ct)
        digest = self.store.put(png)
        return {
            "@type": "ZTE.ImageCapture",
            "device_id": self.device_id,
            "captured_at": utc_now(),
            "png_sha256": digest,
            "object_store_id": digest,
            "content_type": "image/png",
            "pair_id": self.pair_id,
            "scanner_role": self.scanner_role,
        }
