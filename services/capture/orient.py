"""Put a platen scan onto the published letter grid.

Square fiducial is upper-left; circle is lower-right. A sheet fed
backwards is a 180° rotate, not a new ballot. One kitchen-table camera
run twice (right way, then wrong way) is still dual-scan: pair by QR U.
"""

from __future__ import annotations

import math
from io import BytesIO

from PIL import Image

from layout import FIDUCIAL, HEIGHT, MARGIN, WIDTH

# PIL rotate is counterclockwise.
_ROTATE = {0: None, 90: Image.ROTATE_90, 180: Image.ROTATE_180, 270: Image.ROTATE_270}
# A few degrees around page center moves a corner ~120 px. Keep QR out of
# the *picked blob* (aspect/area), not out of the crop.
_CORNER_PAD = MARGIN + FIDUCIAL + 180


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
    pad = _CORNER_PAD
    if corner == "ul":
        box = (0, 0, pad, pad)
    elif corner == "ur":
        box = (WIDTH - pad, 0, WIDTH, pad)
    elif corner == "ll":
        box = (0, HEIGHT - pad, pad, HEIGHT)
    else:
        box = (WIDTH - pad, HEIGHT - pad, WIDTH, HEIGHT)
    return im.crop(box)


_FID_AREA = float(FIDUCIAL * FIDUCIAL)


def _dark_components(crop: Image.Image) -> list[dict]:
    """4-connected dark blobs. QR in a corner crop is a wide grid, not a mark."""
    bw = crop.point(lambda p: 0 if p < 128 else 255)
    pix = bw.load()
    w, h = bw.size
    seen = [[False] * w for _ in range(h)]
    out: list[dict] = []
    for y in range(h):
        for x in range(w):
            if seen[y][x] or pix[x, y] >= 128:
                continue
            stack = [(x, y)]
            seen[y][x] = True
            xs: list[int] = []
            ys: list[int] = []
            while stack:
                cx, cy = stack.pop()
                xs.append(cx)
                ys.append(cy)
                for nx, ny in (
                    (cx - 1, cy),
                    (cx + 1, cy),
                    (cx, cy - 1),
                    (cx, cy + 1),
                ):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and pix[nx, ny] < 128:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            if len(xs) < 20:
                continue
            minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
            box_w = max(1, maxx - minx)
            box_h = max(1, maxy - miny)
            area = len(xs)
            out.append(
                {
                    "area": area,
                    "compact": area / float(box_w * box_h),
                    "aspect": box_w / box_h,
                    "cx": sum(xs) / area,
                    "cy": sum(ys) / area,
                }
            )
    return out


def _pick_fiducial(blobs: list[dict]) -> dict | None:
    best = None
    best_score = -1.0
    for b in blobs:
        if b["area"] < 0.25 * _FID_AREA or b["area"] > 2.0 * _FID_AREA:
            continue
        if b["aspect"] < 0.45 or b["aspect"] > 2.2:
            continue
        if b["compact"] > best_score:
            best_score = b["compact"]
            best = b
    return best


def _blob_stats(crop: Image.Image) -> dict:
    blobs = _dark_components(crop)
    fid = _pick_fiducial(blobs)
    if fid is None:
        return {"fill": 0.0, "compact": 0.0, "ok": False}
    return {
        "fill": fid["area"] / float(crop.size[0] * crop.size[1]),
        "compact": fid["compact"],
        "ok": True,
        "aspect": fid["aspect"],
        "cx": fid["cx"],
        "cy": fid["cy"],
    }


def fiducial_ccw(im: Image.Image) -> int:
    """Degrees CCW to apply so the square sits upper-left."""
    stats = {c: _blob_stats(_corner_crop(im, c)) for c in ("ul", "ur", "ll", "lr")}
    pair_a = stats["ul"]["fill"] + stats["lr"]["fill"]
    pair_b = stats["ur"]["fill"] + stats["ll"]["fill"]
    # Portrait platen (letter/A4) cannot be a 90° sheet. Corner ink from
    # skew is not a landscape ballot. 90/270 only if the raster is already
    # wider than it is tall (true sideways PNG).
    if im.height >= im.width:
        if stats["ul"]["compact"] + 0.05 < stats["lr"]["compact"]:
            return 180
        return 0
    if pair_b > pair_a:
        if stats["ur"]["compact"] >= stats["ll"]["compact"]:
            return 90
        return 270
    if stats["ul"]["compact"] + 0.05 < stats["lr"]["compact"]:
        return 180
    return 0


def apply_ccw(im: Image.Image, deg: int) -> Image.Image:
    op = _ROTATE.get(deg % 360)
    if op is None:
        return im
    return im.transpose(op)


def published_fiducial_centers() -> tuple[tuple[float, float], tuple[float, float]]:
    half = FIDUCIAL / 2.0
    return (
        (MARGIN + half, MARGIN + half),
        (WIDTH - MARGIN - half, HEIGHT - MARGIN - half),
    )


def _dark_centroid(
    crop: Image.Image, origin: tuple[int, int]
) -> tuple[float, float] | None:
    stats = _blob_stats(crop)
    if not stats["ok"]:
        return None
    ox, oy = origin
    return (ox + stats["cx"], oy + stats["cy"])


def fiducial_centers(
    im: Image.Image,
) -> tuple[tuple[float, float], tuple[float, float]] | None:
    page = im.convert("L")
    if page.size != (WIDTH, HEIGHT):
        return None
    pad = _CORNER_PAD
    ul = _dark_centroid(_corner_crop(page, "ul"), (0, 0))
    lr = _dark_centroid(_corner_crop(page, "lr"), (WIDTH - pad, HEIGHT - pad))
    if ul is None or lr is None:
        return None
    return (ul, lr)


def _similarity_affine(
    src: tuple[tuple[float, float], tuple[float, float]],
    dst: tuple[tuple[float, float], tuple[float, float]],
) -> tuple[float, float, float, float, float, float] | None:
    """PIL AFFINE inverse of a two-point Helmert (scale, rotate, translate)."""
    (p1x, p1y), (p2x, p2y) = src
    (q1x, q1y), (q2x, q2y) = dst
    vpx, vpy = p2x - p1x, p2y - p1y
    vqx, vqy = q2x - q1x, q2y - q1y
    plen = math.hypot(vpx, vpy)
    qlen = math.hypot(vqx, vqy)
    if plen < 64.0 or qlen < 64.0:
        return None
    scale = qlen / plen
    if scale < 0.85 or scale > 1.15:
        return None
    cos_a = (vpx * vqx + vpy * vqy) / (plen * qlen)
    sin_a = (vpx * vqy - vpy * vqx) / (plen * qlen)
    cos_a = max(-1.0, min(1.0, cos_a))
    tx = q1x - scale * (cos_a * p1x - sin_a * p1y)
    ty = q1y - scale * (sin_a * p1x + cos_a * p1y)
    inv = 1.0 / scale
    a = inv * cos_a
    b = inv * sin_a
    d = inv * -sin_a
    e = inv * cos_a
    c = -(a * tx + b * ty)
    f = -(d * tx + e * ty)
    return (a, b, c, d, e, f)


def _register_fiducials(im: Image.Image) -> Image.Image:
    """Pin UL square and LR circle onto the published letter centers."""
    src = fiducial_centers(im)
    if src is None:
        return im
    coeffs = _similarity_affine(src, published_fiducial_centers())
    if coeffs is None:
        return im
    return im.transform(
        (WIDTH, HEIGHT),
        Image.AFFINE,
        coeffs,
        resample=Image.Resampling.BICUBIC,
        fillcolor=255,
    )


def canonicalize_image(im: Image.Image) -> Image.Image:
    page = im.convert("L")
    if page.width > page.height:
        page = page.transpose(Image.ROTATE_90)
    page = to_letter(page)
    page = apply_ccw(page, fiducial_ccw(page))
    if page.size != (WIDTH, HEIGHT):
        if page.width > page.height:
            page = page.transpose(Image.ROTATE_90)
        page = to_letter(page)
    return _register_fiducials(page)


def canonicalize_png(png: bytes) -> bytes:
    im = Image.open(BytesIO(png))
    out = canonicalize_image(im)
    buf = BytesIO()
    out.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()
