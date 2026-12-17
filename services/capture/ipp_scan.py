"""IPP Scan ImagingDriver (PWG 5100.17). Device application/ipp; stored object is PNG.

CQRS stays JSON. IPP binary is not a second CQRS dialect.
The device is not the ICD: follow the box, not a clean reading of the spec.
"""

from __future__ import annotations

import os
import ssl
import struct
from datetime import datetime, timezone
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from escl import to_png
from object_store import MemoryObjectStore

ScanOpener = Callable[..., object]

OP_CREATE_JOB = 0x0005
OP_CANCEL_JOB = 0x0008
OP_GET_PRINTER_ATTRIBUTES = 0x000B
OP_GET_NEXT_DOCUMENT_DATA = 0x0033

STATUS_OK = 0x0000

TAG_END = 0x03
TAG_OPERATION = 0x01
TAG_JOB = 0x02
TAG_PRINTER = 0x04

TAG_INTEGER = 0x21
TAG_TEXT = 0x41
TAG_NAME = 0x42
TAG_KEYWORD = 0x44
TAG_URI = 0x45
TAG_CHARSET = 0x47
TAG_NATLANG = 0x48
TAG_MIME = 0x49


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ipp_urlopen(req: Request, timeout: float = 60.0):
    """Lab MFPs often present a self-signed cert. Lab default skips verify."""
    kw: dict = {"timeout": timeout}
    if os.environ.get("ZTE_IPP_INSECURE", "1") == "1":
        kw["context"] = ssl._create_unverified_context()
    return urlopen(req, **kw)


def _u16(n: int) -> bytes:
    return n.to_bytes(2, "big")


def _attr(value_tag: int, name: str, value: bytes) -> bytes:
    nb = name.encode("utf-8")
    return bytes([value_tag]) + _u16(len(nb)) + nb + _u16(len(value)) + value


def encode_ipp(
    operation: int,
    request_id: int,
    attrs: list[tuple[int, str, bytes]],
    *,
    group: int = TAG_OPERATION,
) -> bytes:
    body = bytearray()
    body += struct.pack(">BBHI", 2, 0, operation, request_id)
    body.append(group)
    for tag, name, value in attrs:
        body += _attr(tag, name, value)
    body.append(TAG_END)
    return bytes(body)


def parse_ipp(raw: bytes) -> tuple[int, int, dict[str, list[str]], bytes]:
    if len(raw) < 8:
        raise ValueError("IPP message too short")
    _ver_maj, _ver_min, status, _rid = struct.unpack(">BBHI", raw[:8])
    i = 8
    found: dict[str, list[str]] = {}
    while i < len(raw):
        tag = raw[i]
        i += 1
        if tag == TAG_END:
            break
        if tag in (TAG_OPERATION, TAG_JOB, TAG_PRINTER, 0x05):
            continue
        if i + 2 > len(raw):
            break
        nlen = int.from_bytes(raw[i : i + 2], "big")
        i += 2
        name = raw[i : i + nlen].decode("utf-8", "replace")
        i += nlen
        if i + 2 > len(raw):
            break
        vlen = int.from_bytes(raw[i : i + 2], "big")
        i += 2
        value = raw[i : i + vlen]
        i += vlen
        if tag == TAG_INTEGER and len(value) == 4:
            text = str(int.from_bytes(value, "big"))
        else:
            text = value.decode("utf-8", "replace")
        if name:
            found.setdefault(name, []).append(text)
        elif found:
            last = next(reversed(found))
            found[last].append(text)
    return status, _rid, found, raw[i:]


def parse_printer_attributes(attrs: dict[str, list[str]]) -> dict:
    blob = " ".join(k + " ".join(v) for k, v in attrs.items()).lower()
    if "cvr" in blob or "contest" in blob or attrs.get("has_totals"):
        raise ValueError("scanner totals forbidden")
    name = (
        (attrs.get("printer-make-and-model") or attrs.get("printer-name") or [""])[0]
    )
    formats = attrs.get("document-format-supported") or ["image/png"]
    sources = attrs.get("input-source-supported") or ["platen"]
    xres: list[int] = []
    for item in attrs.get("printer-resolution-supported") or []:
        if item.isdigit():
            xres.append(int(item))
    if not xres:
        xres = [300]
    mapped = []
    for src in sources:
        low = src.lower()
        if low in ("platen", "glass"):
            mapped.append("Platen")
        elif low in ("adf", "feeder", "automatic-document-feeder"):
            mapped.append("Feeder")
        else:
            mapped.append(src)
    return {
        "@type": "ZTE.ScannerCapabilities",
        "make_and_model": name,
        "document_formats": list(formats),
        "input_sources": mapped,
        "x_resolutions": xres,
        "has_totals": False,
    }


class IppScanImagingDriver:
    """Pull one page over IPP Scan. If the box adds a tally URL, do not call it."""

    def __init__(
        self,
        base_url: str,
        *,
        device_id: str | None = None,
        opener: ScanOpener | None = None,
        store: MemoryObjectStore | None = None,
        scanner_role: str = "a",
        pair_id: str = "ipp-pair",
        timeout: float = 180.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.device_id = device_id or self.base_url
        self._open = opener or ipp_urlopen
        self.store = store or MemoryObjectStore()
        self.scanner_role = scanner_role
        self.pair_id = pair_id
        self.timeout = timeout
        self._rid = 1

    def _next_rid(self) -> int:
        self._rid += 1
        return self._rid

    def _post(self, payload: bytes) -> bytes:
        req = Request(
            self.base_url,
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/ipp",
                "Accept": "application/ipp, image/png, image/jpeg",
            },
        )
        try:
            with self._open(req, timeout=self.timeout) as resp:
                return resp.read()
        except HTTPError as e:
            raw = e.read() if hasattr(e, "read") else b""
            if raw:
                return raw
            raise
        except URLError as e:
            raise RuntimeError(f"IPP Scan failed: {e}") from e

    def _op_attrs(self) -> list[tuple[int, str, bytes]]:
        uri = self.base_url.encode("utf-8")
        return [
            (TAG_CHARSET, "attributes-charset", b"utf-8"),
            (TAG_NATLANG, "attributes-natural-language", b"en"),
            (TAG_URI, "printer-uri", uri),
        ]

    def capabilities(self) -> dict:
        raw = self._post(
            encode_ipp(OP_GET_PRINTER_ATTRIBUTES, self._next_rid(), self._op_attrs())
        )
        status, _rid, attrs, _data = parse_ipp(raw)
        if status not in (STATUS_OK,):
            raise RuntimeError(f"IPP Get-Printer-Attributes status {status:#06x}")
        caps = parse_printer_attributes(attrs)
        caps["device_id"] = self.device_id
        return caps

    def emit_image(self) -> dict:
        caps = self.capabilities()
        formats = [f.lower() for f in (caps.get("document_formats") or [])]
        if formats and not any(
            f in ("image/png", "image/jpeg", "image/jpg") for f in formats
        ):
            raise RuntimeError("scanner format is not a still image")
        created = self._post(
            encode_ipp(OP_CREATE_JOB, self._next_rid(), self._op_attrs())
        )
        status, _rid, attrs, _data = parse_ipp(created)
        if status != STATUS_OK:
            raise RuntimeError(f"IPP Create-Job status {status:#06x}")
        job_id = (attrs.get("job-id") or ["0"])[0]
        job_uri = (attrs.get("job-uri") or [self.base_url])[0]
        try:
            job_attrs = list(self._op_attrs())
            job_attrs.append((TAG_INTEGER, "job-id", int(job_id).to_bytes(4, "big")))
            job_attrs.append((TAG_URI, "job-uri", job_uri.encode("utf-8")))
            nxt = self._post(
                encode_ipp(
                    OP_GET_NEXT_DOCUMENT_DATA, self._next_rid(), job_attrs
                )
            )
            st, _rid, _a, data = parse_ipp(nxt)
            if st != STATUS_OK:
                raise RuntimeError(f"IPP Get-Next-Document-Data status {st:#06x}")
            if not data:
                raise RuntimeError("IPP Get-Next-Document-Data returned no document")
            png = to_png(data, "image/png" if data.startswith(b"\x89PNG") else "image/jpeg")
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
        finally:
            try:
                cancel = list(self._op_attrs())
                cancel.append((TAG_INTEGER, "job-id", int(job_id).to_bytes(4, "big")))
                self._post(encode_ipp(OP_CANCEL_JOB, self._next_rid(), cancel))
            except (HTTPError, URLError, OSError, ValueError, RuntimeError):
                pass
