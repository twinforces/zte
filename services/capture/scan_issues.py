"""Pretend platen mistakes: a small skew and an optional upside-down feed.

The virtual election skips a real ADF. These rasters still go through
`orient.canonicalize_then_strip` before occupancy counters see them.
"""

from __future__ import annotations

import hashlib
import random
from io import BytesIO

from PIL import Image

# White bed around the sheet so ±10° does not clip fiducials, then crop
# back to the original raster size (letter or landscape letter).
_PAD = 420


def scan_rng(seed: str) -> random.Random:
    return random.Random(hashlib.sha256(f"zte-scan:{seed}".encode()).digest())


def abuse_scan(
    png: bytes,
    *,
    seed: str,
    rng: random.Random | None = None,
    skew: float | None = None,
    flip: bool | None = None,
) -> tuple[bytes, dict]:
    """Skew −10..+10° and maybe rotate 180°. Not a left-right mirror."""
    rng = rng or scan_rng(seed)
    if skew is None:
        skew = rng.uniform(-10.0, 10.0)
    if flip is None:
        flip = bool(rng.randrange(2))
    im = Image.open(BytesIO(png)).convert("L")
    if flip:
        im = im.transpose(Image.ROTATE_180)
    w, h = im.size
    canvas = Image.new("L", (w + 2 * _PAD, h + 2 * _PAD), 255)
    canvas.paste(im, (_PAD, _PAD))
    rot = canvas.rotate(skew, resample=Image.Resampling.BICUBIC, fillcolor=255)
    buf = BytesIO()
    rot.save(buf, format="PNG")
    return buf.getvalue(), {
        "skew_deg": round(skew, 3),
        "flip_180": flip,
        "width": rot.size[0],
        "height": rot.size[1],
    }
