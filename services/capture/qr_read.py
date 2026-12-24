"""Read the sheet QR off a 300 dpi PNG. Cameras name the paper; clerks do not."""

from __future__ import annotations

from io import BytesIO

import cv2
import numpy as np
from PIL import Image

from layout import HEIGHT, WIDTH
from orient import canonicalize_png
from sheet_sign import parse_sheet_payload


def _pages(png: bytes) -> list[Image.Image]:
    im = Image.open(BytesIO(png)).convert("RGB")
    if im.size == (WIDTH, HEIGHT):
        return [im]
    if im.size[0] == WIDTH and im.size[1] % HEIGHT == 0:
        n = im.size[1] // HEIGHT
        return [
            im.crop((0, i * HEIGHT, WIDTH, (i + 1) * HEIGHT)) for i in range(n)
        ]
    raise ValueError("scan is not letter 300 dpi")


def payload_printed_code(payload: str) -> str | None:
    signed = parse_sheet_payload(payload)
    if signed:
        return signed["printed_code"]
    if "/p" in (payload or ""):
        return payload.split("/p", 1)[0]
    return None


def _first_payload(values) -> str:
    for data in values or []:
        text = (data if isinstance(data, str) else str(data or "")).strip()
        if text:
            return text
    return ""


def _decode_multi(det: cv2.QRCodeDetector, arr: np.ndarray) -> str:
    """Two overlay QRs: OpenCV's single-code path often returns empty."""
    try:
        result = det.detectAndDecodeMulti(arr)
    except cv2.error:
        return ""
    if not result:
        return ""
    if isinstance(result[0], (bool, np.bool_)):
        ok, decoded = bool(result[0]), result[1]
        if not ok:
            return ""
        return _first_payload(decoded)
    return _first_payload(result[0])


def _decode_array(arr: np.ndarray) -> str:
    det = cv2.QRCodeDetector()
    scales = [arr]
    if arr.size and min(arr.shape[:2]) >= 32:
        for fx in (2, 3):
            scales.append(
                cv2.resize(arr, None, fx=fx, fy=fx, interpolation=cv2.INTER_CUBIC)
            )
    for src in scales:
        data, _pts, _ = det.detectAndDecode(src)
        hit = (data or "").strip()
        if hit:
            return hit
        hit = _decode_multi(det, src)
        if hit:
            return hit
    return ""


def _crop_barcode(page: Image.Image, bc: dict) -> Image.Image | None:
    if not bc:
        return None
    # 5 mm overlay walk is ~59 px; pad must still contain the moved square.
    pad = 80
    x = int(bc["x"]) - pad
    y = int(bc["y"]) - pad
    w = int(bc["width"]) + 2 * pad
    h = int(bc["height"]) + 2 * pad
    return page.crop((max(0, x), max(0, y), x + w, y + h))


def _face_barcode_boxes(face: dict) -> list[dict]:
    from layout import face_barcodes

    return face_barcodes(face or {})


def read_qr_payloads(png: bytes, book: dict | None = None) -> list[str]:
    """One payload per letter face, reading order. UR or LL is enough."""
    png = canonicalize_png(png, book)
    pages = _pages(png)
    faces = (book or {}).get("faces") or [{}] * len(pages)
    out: list[str] = []
    for page, face in zip(pages, faces):
        payload = ""
        for bc in _face_barcode_boxes(face) if face else []:
            crop = _crop_barcode(page, bc)
            if crop is None:
                continue
            payload = _decode_array(np.array(crop))
            if payload:
                break
        if not payload:
            payload = _decode_array(np.array(page))
        if not payload:
            raise ValueError("qr_unreadable")
        out.append(payload)
    return out


def read_printed_code(png: bytes, book: dict | None = None) -> str:
    payloads = read_qr_payloads(png, book)
    codes = [payload_printed_code(p) for p in payloads]
    if not codes or any(c is None for c in codes):
        raise ValueError("qr_unreadable")
    if len(set(codes)) != 1:
        raise ValueError("qr_page_mismatch")
    return codes[0]
