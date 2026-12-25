"""Put a platen scan onto the published letter grid.

Square fiducial is upper-left; circle is lower-right. A sheet fed
backwards is a 180° rotate, not a new ballot. One kitchen-table camera
run twice (right way, then wrong way) is still dual-scan: pair by QR U.
"""

from __future__ import annotations

import math
from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageDraw

from layout import (
    FIDUCIAL,
    HEIGHT,
    MARGIN,
    WIDTH,
    cached_style_page,
    overlay_rects,
)

# PIL rotate is counterclockwise.
_ROTATE = {0: None, 90: Image.ROTATE_90, 180: Image.ROTATE_180, 270: Image.ROTATE_270}
# ±10° around page center moves a corner ~360 px. A padded platen
# scan insets the sheet. Keep QR out of the *picked blob*.
_CORNER_PAD = MARGIN + FIDUCIAL + 660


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


def _page_pad(im: Image.Image) -> int:
    w, h = im.size
    return min(_CORNER_PAD, max(32, w // 2), max(32, h // 2))


def _corner_crop(im: Image.Image, corner: str) -> Image.Image:
    w, h = im.size
    pad = _page_pad(im)
    if corner == "ul":
        box = (0, 0, pad, pad)
    elif corner == "ur":
        box = (w - pad, 0, w, pad)
    elif corner == "ll":
        box = (0, h - pad, pad, h)
    else:
        box = (w - pad, h - pad, w, h)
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
    w, h = page.size
    pad = _page_pad(page)
    ul = _dark_centroid(_corner_crop(page, "ul"), (0, 0))
    lr = _dark_centroid(_corner_crop(page, "lr"), (w - pad, h - pad))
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
    if scale < 0.72 or scale > 1.28:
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


def style_correlation_mask(face: dict) -> Image.Image:
    """255 = oval strokes, contest-box outlines, write-in outlines. Not the whole letter.

    Interiors stay off so a filled bubble does not pull the warp. Corners
    and the U overlay are already a different pass.
    """
    m = Image.new("L", (WIDTH, HEIGHT), 0)
    d = ImageDraw.Draw(m)
    for r in face.get("selection_regions") or []:
        d.ellipse(
            [r["x"], r["y"], r["x"] + r["width"], r["y"] + r["height"]],
            outline=255,
            width=7,
        )
    for rule in face.get("rules") or []:
        d.line(
            [(rule["x"], rule["y"]), (rule["x2"], rule["y"])],
            fill=255,
            width=5,
        )
    for box in face.get("contest_boxes") or []:
        d.rectangle(
            [
                int(box["x"]),
                int(box["y"]),
                int(box["x"]) + int(box["width"]),
                int(box["y"]) + int(box["height"]),
            ],
            outline=255,
            width=5,
        )
    for box in face.get("write_in_boxes") or []:
        d.rectangle(
            [
                box["x"],
                box["y"],
                box["x"] + box["width"],
                box["y"] + box["height"],
            ],
            outline=255,
            width=4,
        )
    return m


def _u8(im: Image.Image) -> np.ndarray:
    return np.asarray(im.convert("L"), dtype=np.uint8)


def _warp_ok(warp: np.ndarray) -> bool:
    a, b, c = float(warp[0, 0]), float(warp[0, 1]), float(warp[0, 2])
    d, e, f = float(warp[1, 0]), float(warp[1, 1]), float(warp[1, 2])
    if abs(a - 1.0) > 0.12 or abs(e - 1.0) > 0.12:
        return False
    if abs(b) > 0.12 or abs(d) > 0.12:
        return False
    if abs(c) > 160 or abs(f) > 160:
        return False
    return True


def _text_shift(templ: np.ndarray, scan: np.ndarray, mask: np.ndarray) -> tuple[float, float] | None:
    """Translation of the oval-stroke patch inside the scan."""
    ys, xs = np.where((templ < 160) & (mask > 128))
    if xs.size < 400:
        return None
    mx, my = int(np.median(xs)), int(np.median(ys))
    pw, ph = 480, 360
    x0 = max(0, min(templ.shape[1] - pw, mx - pw // 2))
    y0 = max(0, min(templ.shape[0] - ph, my - ph // 2))
    x1, y1 = x0 + pw, y0 + ph
    if x1 > templ.shape[1] or y1 > templ.shape[0]:
        return None
    patch = templ[y0:y1, x0:x1]
    if scan.shape[0] <= patch.shape[0] or scan.shape[1] <= patch.shape[1]:
        return None
    res = cv2.matchTemplate(scan, patch, cv2.TM_CCOEFF_NORMED)
    _min, maxv, _minloc, maxloc = cv2.minMaxLoc(res)
    if maxv < 0.25:
        return None
    dx = float(maxloc[0] - x0)
    dy = float(maxloc[1] - y0)
    return dx, dy


def _register_style(im: Image.Image, face: dict) -> Image.Image:
    """Text-patch translation plus ECC onto cached_style_page."""
    if not face.get("selection_regions") and not face.get("labels"):
        return im
    try:
        templ = cached_style_page(face).convert("L").resize(
            (WIDTH, HEIGHT), Image.Resampling.NEAREST
        )
    except (KeyError, TypeError, ValueError):
        return im
    mask = style_correlation_mask(face)
    ink = (_u8(templ) < 160) & (_u8(mask) > 128)
    if int(ink.sum()) < 600:
        return im
    scan = _u8(im)
    templ_a = _u8(templ)
    mask_a = (ink.astype(np.uint8)) * 255
    shift = _text_shift(templ_a, scan, mask_a)
    if shift is None:
        return im
    dx, dy = shift
    step0 = 8
    warp = np.array(
        [[1.0, 0.0, dx / step0], [0.0, 1.0, dy / step0]],
        dtype=np.float32,
    )
    criteria = (
        cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS,
        40,
        1e-4,
    )
    last_step = step0
    for step in (8, 4):
        tw = max(32, templ_a.shape[1] // step)
        th = max(32, templ_a.shape[0] // step)
        t = cv2.resize(templ_a, (tw, th), interpolation=cv2.INTER_AREA)
        s = cv2.resize(scan, (tw, th), interpolation=cv2.INTER_AREA)
        m = cv2.resize(mask_a, (tw, th), interpolation=cv2.INTER_NEAREST)
        w = warp.copy()
        w[:, 2] *= last_step / step
        try:
            _cc, w = cv2.findTransformECC(
                t.astype(np.float32),
                s.astype(np.float32),
                w,
                cv2.MOTION_AFFINE,
                criteria,
                m,
                5,
            )
        except cv2.error:
            if step == 8:
                last_step = step0
                break
            break
        warp = w
        last_step = step
    full = warp.copy()
    full[:, 2] *= last_step
    if not _warp_ok(full):
        return im
    coeffs = (
        float(full[0, 0]),
        float(full[0, 1]),
        float(full[0, 2]),
        float(full[1, 0]),
        float(full[1, 1]),
        float(full[1, 2]),
    )
    return im.transform(
        (WIDTH, HEIGHT),
        Image.AFFINE,
        coeffs,
        resample=Image.Resampling.BICUBIC,
        fillcolor=255,
    )


def canonicalize_image(im: Image.Image, face: dict | None = None) -> Image.Image:
    page = im.convert("L")
    if page.width > page.height:
        page = page.transpose(Image.ROTATE_90)
    page = apply_ccw(page, fiducial_ccw(page))
    if fiducial_centers(page) is None and page.size != (WIDTH, HEIGHT):
        page = to_letter(page)
        page = apply_ccw(page, fiducial_ccw(page))
    page = _register_fiducials(page)
    if page.size != (WIDTH, HEIGHT):
        page = to_letter(page)
    if face:
        page = _register_style(page, face)
    return page


def _split_letter_pages(im: Image.Image) -> list[Image.Image]:
    page = im.convert("L")
    if page.size[0] == WIDTH and page.size[1] >= HEIGHT and page.size[1] % HEIGHT == 0:
        n = page.size[1] // HEIGHT
        if n > 1:
            return [
                page.crop((0, i * HEIGHT, WIDTH, (i + 1) * HEIGHT)) for i in range(n)
            ]
    return [page]


def canonicalize_png(png: bytes, book: dict | None = None) -> bytes:
    im = Image.open(BytesIO(png))
    faces = (book or {}).get("faces") or []
    pages = _split_letter_pages(im)
    outs = [
        canonicalize_image(page, faces[i] if i < len(faces) else None)
        for i, page in enumerate(pages)
    ]
    return _stack_letter_pngs(outs)


def _stack_letter_pngs(outs: list[Image.Image]) -> bytes:
    if len(outs) == 1:
        canvas = outs[0]
    else:
        canvas = Image.new("L", (WIDTH, HEIGHT * len(outs)), 255)
        for i, page in enumerate(outs):
            canvas.paste(page, (0, i * HEIGHT))
    buf = BytesIO()
    canvas.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()


# Residual warp after ECC. Overlay boxes are style-grid, not platen pixels.
_STRIP_PAD = 12


def strip_overlay_image(im: Image.Image, face: dict) -> Image.Image:
    """White-out QR and U note. `im` must already be on the published grid."""
    out = im.convert("L").copy()
    d = ImageDraw.Draw(out)
    for x0, y0, x1, y1 in overlay_rects(face or {}):
        d.rectangle(
            [x0 - _STRIP_PAD, y0 - _STRIP_PAD, x1 + _STRIP_PAD, y1 + _STRIP_PAD],
            fill=255,
        )
    return out


def strip_overlay_png(png: bytes, book: dict | None = None) -> bytes:
    """Blank overlay on style-grid pages. Does not rotate. Orient first."""
    im = Image.open(BytesIO(png)).convert("L")
    faces = (book or {}).get("faces") or []
    pages = _split_letter_pages(im)
    outs = []
    for i, page in enumerate(pages):
        face = faces[i] if i < len(faces) else (faces[0] if faces else {})
        outs.append(strip_overlay_image(page, face) if face else page)
    return _stack_letter_pngs(outs)


def canonicalize_then_strip(png: bytes, book: dict | None = None) -> bytes:
    """Right-way-up, then drop U. The only safe strip order."""
    return strip_overlay_png(canonicalize_png(png, book), book)
