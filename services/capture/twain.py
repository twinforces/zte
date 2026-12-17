"""TWAIN Direct ImagingDriver. Device HTTPS+JSON; stored object is PNG.

CQRS stays JSON. Device session JSON is not a second CQRS dialect.
The device is not the ICD: follow the box, not a clean reading of the spec.
"""

from __future__ import annotations

import json
import os
import ssl
from datetime import datetime, timezone
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from escl import to_png
from object_store import MemoryObjectStore, sha256_hex

ScanOpener = Callable[..., object]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def twain_urlopen(req: Request, timeout: float = 60.0):
    """Lab MFPs often present a self-signed cert. Lab default skips verify."""
    kw: dict = {"timeout": timeout}
    if os.environ.get("ZTE_TWAIN_INSECURE", "1") == "1":
        kw["context"] = ssl._create_unverified_context()
    return urlopen(req, **kw)


def parse_info(doc: dict) -> dict:
    """Make, formats, sources. Never contest totals."""
    if doc.get("has_totals") or "cvr" in doc or "contest" in str(doc).lower():
        raise ValueError("scanner totals forbidden")
    name = (
        doc.get("name")
        or doc.get("make_and_model")
        or doc.get("device_name")
        or ""
    )
    formats = doc.get("document_formats") or doc.get("formats") or ["image/png"]
    sources = doc.get("input_sources") or doc.get("sources") or ["Platen"]
    xres = doc.get("x_resolutions") or [300]
    return {
        "@type": "ZTE.ScannerCapabilities",
        "make_and_model": name,
        "document_formats": list(formats),
        "input_sources": list(sources),
        "x_resolutions": [int(x) for x in xres],
        "has_totals": False,
    }


def session_command(method: str, session_id: str | None = None) -> bytes:
    body: dict = {
        "kind": "twainlocalscanner",
        "commandId": str(uuid4()),
        "method": method,
    }
    if session_id:
        body["sessionId"] = session_id
    return json.dumps(body, separators=(",", ":")).encode("utf-8")


class TwainDirectImagingDriver:
    """Pull one page over TWAIN Direct session JSON. If the box adds a tally URL, do not call it."""

    def __init__(
        self,
        base_url: str,
        *,
        device_id: str | None = None,
        opener: ScanOpener | None = None,
        store: MemoryObjectStore | None = None,
        scanner_role: str = "a",
        pair_id: str = "twain-pair",
        timeout: float = 180.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.device_id = device_id or self.base_url
        self._open = opener or twain_urlopen
        self.store = store or MemoryObjectStore()
        self.scanner_role = scanner_role
        self.pair_id = pair_id
        self.timeout = timeout

    def _url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        if not path.startswith("/"):
            path = "/" + path
        return self.base_url + path

    def _json(self, req: Request) -> dict:
        with self._open(req, timeout=self.timeout) as resp:
            raw = resp.read()
        if not raw:
            return {}
        doc = json.loads(raw.decode("utf-8"))
        if not isinstance(doc, dict):
            raise ValueError("TWAIN Direct body must be an object")
        return doc

    def capabilities(self) -> dict:
        req = Request(
            self._url("/privet/info"),
            headers={"Accept": "application/json"},
        )
        caps = parse_info(self._json(req))
        caps["device_id"] = self.device_id
        return caps

    def _session(self, method: str, session_id: str | None = None) -> dict:
        req = Request(
            self._url("/privet/twaindirect/session"),
            data=session_command(method, session_id),
            method="POST",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )
        try:
            return self._json(req)
        except HTTPError as e:
            raw = e.read() if hasattr(e, "read") else b""
            if raw:
                return json.loads(raw.decode("utf-8"))
            raise

    def emit_image(self) -> dict:
        caps = self.capabilities()
        formats = [f.lower() for f in (caps.get("document_formats") or [])]
        if formats and not any(
            f in ("image/png", "image/jpeg", "image/jpg") for f in formats
        ):
            raise RuntimeError("scanner format is not a still image")
        created = self._session("createSession")
        results = created.get("results") or created
        session = results.get("session") or results
        session_id = session.get("sessionId") or session.get("session_id")
        if not session_id:
            raise RuntimeError("TWAIN Direct createSession returned no sessionId")
        try:
            started = self._session("startCapturing", session_id)
            block = started.get("results") or started
            image_url = (
                block.get("imageBlockUrl")
                or block.get("image_url")
                or (block.get("session") or {}).get("imageBlockUrl")
            )
            if not image_url:
                raise RuntimeError("TWAIN Direct startCapturing returned no image URL")
            req = Request(
                self._url(image_url),
                headers={"Accept": "image/png, image/jpeg"},
            )
            try:
                with self._open(req, timeout=self.timeout) as resp:
                    raw = resp.read()
                    ct = resp.headers.get("Content-Type") or "image/png"
            except URLError as e:
                raise RuntimeError(f"TWAIN Direct image failed: {e}") from e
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
        finally:
            try:
                self._session("closeSession", session_id)
            except (HTTPError, URLError, OSError, ValueError):
                pass
