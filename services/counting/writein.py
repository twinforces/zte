"""Occupied write-in ovals → handwriting crops for humans.

Do not read the ink. Pre-registered list plus parallel people.
Residual choice is not_on_list. No silent majority on disagreement.
"""

from __future__ import annotations

from io import BytesIO

from PIL import Image

from agree import utc_now
from layout import HEIGHT
from uuidv7 import uuidv7

NOT_ON_LIST = "not_on_list"


def occupied_writein_ids(wire: dict) -> set[str]:
    return {
        m["option_id"]
        for m in (wire.get("marks") or [])
        if m.get("state") == "mark" and m.get("option_id")
    }


def crop_occupied_writeins(
    book: dict,
    wire: dict,
    png: bytes,
) -> list[dict]:
    """Crop WriteInBox pixels from the camera PNG for occupied ovals only."""
    occupied = occupied_writein_ids(wire)
    im = Image.open(BytesIO(png)).convert("L")
    crops = []
    for face in book.get("faces") or []:
        page = int(face.get("page") or 1)
        y_off = (page - 1) * HEIGHT
        for box in face.get("write_in_boxes") or []:
            oid = box.get("option_id")
            if oid not in occupied:
                continue
            x = int(box["x"])
            y = int(box["y"]) + y_off
            w = int(box["width"])
            h = int(box["height"])
            crop = im.crop((x, y, x + w, y + h))
            buf = BytesIO()
            crop.save(buf, format="PNG")
            crops.append(
                {
                    "@type": "ZTE.WriteInCrop",
                    "id": uuidv7(),
                    "ballot_id": wire.get("ballot_id") or "",
                    "contest_id": box.get("contest_id") or "",
                    "option_id": oid,
                    "width": crop.size[0],
                    "height": crop.size[1],
                    "png": buf.getvalue(),
                }
            )
    return crops


def resolve_writein_humans(
    marks: list[dict],
    registered: list[str],
    *,
    crop_id: str,
    decided_at: str | None = None,
) -> dict:
    """marks: [{actor_id, choice}, ...]. choice is a registered id or not_on_list."""
    if len(marks) < 2:
        raise ValueError("write-in marking needs at least two people")
    allowed = set(registered) | {NOT_ON_LIST}
    for m in marks:
        choice = m.get("choice")
        if choice not in allowed:
            raise ValueError("choice is not on the pre-registered list")
    choices = [m["choice"] for m in marks]
    stamp = decided_at or utc_now()
    if len(set(choices)) == 1:
        return {
            "status": "agreed",
            "choice": choices[0],
            "crop_id": crop_id,
            "decided_at": stamp,
            "disagreement": None,
        }
    return {
        "status": "disagreed",
        "choice": None,
        "crop_id": crop_id,
        "decided_at": stamp,
        "disagreement": {
            "@type": "ZTE.WriteInDisagreement",
            "crop_id": crop_id,
            "actor_ids": [m["actor_id"] for m in marks],
            "choices": choices,
            "summary": "human write-in marks differ; no silent majority",
            "detected_at": stamp,
        },
    }
