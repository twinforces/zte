"""Put a platen scan onto the published letter grid.

Square fiducial is upper-left; circle is lower-right. A sheet fed
backwards is a 180° rotate, not a new ballot. One kitchen-table camera
run twice (right way, then wrong way) is still dual-scan: pair by QR U.
"""

from __future__ import annotations

from io import BytesIO

from PIL import Image

from layout import FIDUCIAL, HEIGHT, MARGIN, WIDTH

# PIL rotate is counterclockwise.
_ROTATE = {0: None, 90: Image.ROTATE_90, 180: Image.ROTATE_180, 270: Image.ROTATE_270}


def to_letter(im: Image.Image) -> Image.Image:
    """Scale and pad to 300 dpi letter. Scanner margins stay white."""
    rgb = im.convert("L")
    if rgb.size == (WIDTH, HEIGHT):
        return rgb
    scale = min(WIDTH / rgb.width, HEIGHT / rgb.height)
    nw = max(1, int(rgb.width * scale))
    nh = max(1, int(rgb.height * scale))
    fitted = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("L", (WIDTH, HEIGHT), 255)
    canvas.paste(fitted, ((WIDTH - nw) // 2, (HEIGHT - nh) // 2))
    return canvas


def _corner_crop(im: Image.Image, corner: str) -> Image.Image:
    pad = MARGIN + FIDUCIAL + 24
    if corner == "ul":
        box = (0, 0, pad, pad)
    elif corner == "ur":
        box = (WIDTH - pad, 0, WIDTH, pad)
    elif corner == "ll":
        box = (0, HEIGHT - pad, pad, HEIGHT)
    else:
        box = (WIDTH - pad, HEIGHT - pad, WIDTH, HEIGHT)
    return im.crop(box)


def _blob_stats(crop: Image.Image) -> dict:
    bw = crop.point(lambda p: 0 if p < 128 else 255)
    pix = list(bw.getdata())
    w, h = bw.size
    dark = [(i, p) for i, p in enumerate(pix) if p < 128]
    if len(dark) < 20:
        return {"fill": 0.0, "compact": 0.0, "ok": False}
    xs = [i % w for i, _ in dark]
    ys = [i // w for i, _ in dark]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    bw = max(1, maxx - minx)
    bh = max(1, maxy - miny)
    area = len(dark)
    bbox = float(bw * bh)
    compact = area / bbox if bbox else 0.0
    return {
        "fill": area / float(crop.size[0] * crop.size[1]),
        "compact": compact,
        "ok": True,
        "aspect": bw / bh,
    }


def fiducial_ccw(im: Image.Image) -> int:
    """Degrees CCW to apply so the square sits upper-left."""
    stats = {c: _blob_stats(_corner_crop(im, c)) for c in ("ul", "ur", "ll", "lr")}
    pair_a = stats["ul"]["fill"] + stats["lr"]["fill"]
    pair_b = stats["ur"]["fill"] + stats["ll"]["fill"]
    if pair_a >= pair_b:
        # Square fills its bbox more than the circle (π/4).
        if stats["ul"]["compact"] + 0.05 < stats["lr"]["compact"]:
            return 180
        return 0
    if stats["ur"]["compact"] >= stats["ll"]["compact"]:
        return 90
    return 270


def apply_ccw(im: Image.Image, deg: int) -> Image.Image:
    op = _ROTATE.get(deg % 360)
    if op is None:
        return im
    return im.transpose(op)


def canonicalize_image(im: Image.Image) -> Image.Image:
    page = im.convert("L")
    if page.width > page.height:
        page = page.transpose(Image.ROTATE_90)
    page = to_letter(page)
    return apply_ccw(page, fiducial_ccw(page))


def canonicalize_png(png: bytes) -> bytes:
    im = Image.open(BytesIO(png))
    out = canonicalize_image(im)
    buf = BytesIO()
    out.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()
