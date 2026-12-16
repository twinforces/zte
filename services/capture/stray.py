"""Ink outside selection regions is a stray mark. Detect. Do not crop."""

from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw

from hopper import utc_now
from layout import HEIGHT, WIDTH, cached_style_page, overlay_sheet_ids, stamp_book
from object_store import sha256_hex
from orient import canonicalize_png

# ~1 mm² at 300 dpi. Sensor dust is smaller; a sharpie tick is larger.
STRAY_MIN_PIXELS = 144


def _pages(png: bytes) -> list[Image.Image]:
    im = Image.open(BytesIO(png)).convert("L")
    if im.size == (WIDTH, HEIGHT):
        return [im]
    if im.size[0] == WIDTH and im.size[1] % HEIGHT == 0:
        n = im.size[1] // HEIGHT
        return [
            im.crop((0, i * HEIGHT, WIDTH, (i + 1) * HEIGHT)) for i in range(n)
        ]
    raise ValueError("scan is not letter 300 dpi")


def allowed_mask(face: dict) -> Image.Image:
    """Ovals, write-in crops, and the QR strip. Printed face cancels vs style."""
    m = Image.new("L", (WIDTH, HEIGHT), 0)
    d = ImageDraw.Draw(m)
    for r in face.get("selection_regions") or []:
        d.ellipse(
            [r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]],
            fill=255,
        )
    for box in face.get("write_in_boxes") or []:
        d.rectangle(
            [
                box["x"],
                box["y"],
                box["x"] + box["width"],
                box["y"] + box["height"],
            ],
            fill=255,
        )
    bc = face.get("barcode") or {}
    if bc:
        pad = 12
        d.rectangle(
            [
                int(bc["x"]) - pad,
                int(bc["y"]) - pad,
                int(bc["x"]) + int(bc["width"]) + pad,
                int(bc["y"]) + int(bc["height"]) + pad,
            ],
            fill=255,
        )
    for lab in face.get("labels") or []:
        if lab.get("kind") != "u_note":
            continue
        d.rectangle(
            [lab["x"], lab["y"], lab["x"] + 900, lab["y"] + 48],
            fill=255,
        )
    return m


def extra_ink_pixels(
    scan: Image.Image, empty: Image.Image, mask: Image.Image
) -> int:
    extra = 0
    for sp, ep, allow in zip(scan.getdata(), empty.getdata(), mask.getdata()):
        if allow >= 128:
            continue
        if sp < ep - 24 or (sp < 96 and ep >= 160):
            extra += 1
    return extra


def detect_stray(
    png: bytes,
    book: dict,
    printed_code: str,
    *,
    png_sha256: str | None = None,
) -> dict | None:
    """None if extra ink is below the dust floor. Else ZTE.StrayMarkEvent."""
    png = canonicalize_png(png, book)
    stamped = stamp_book(book, printed_code)
    pages = _pages(png)
    faces = stamped.get("faces") or []
    if len(pages) != len(faces):
        raise ValueError("page count does not match ballot book")
    total = 0
    for page_im, face in zip(pages, faces):
        empty = overlay_sheet_ids(cached_style_page(face), face)
        total += extra_ink_pixels(page_im, empty, allowed_mask(face))
    if total < STRAY_MIN_PIXELS:
        return None
    return {
        "@type": "ZTE.StrayMarkEvent",
        "png_sha256": png_sha256 or sha256_hex(png),
        "detected_at": utc_now(),
        "extra_pixels": total,
        "note": "ink outside selection regions; none allowed",
    }
