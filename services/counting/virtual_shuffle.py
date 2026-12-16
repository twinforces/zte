"""Virtual shuffler: permute committed images before each CounterDriver.

Scan order is a side channel. Each counter gets its own attested seed.
Same seed, same order. Totals must still agree. Not the precinct hopper.
Not the lab PNG feeder. Domain is zte-count: so a lab seed cannot collide.
"""

from __future__ import annotations

import hashlib

from agree import utc_now
from nist_out import canonical_sha256


def permute_committed(items: list, seed: str) -> list:
    """Fisher–Yates with SHA-256(zte-count:{seed}:{i}). Does not mutate items."""
    out = list(items)
    n = len(out)
    for i in range(n - 1, 0, -1):
        digest = hashlib.sha256(f"zte-count:{seed}:{i}".encode("utf-8")).digest()
        j = int.from_bytes(digest[:8], "big") % (i + 1)
        out[i], out[j] = out[j], out[i]
    return out


def virtual_shuffle(
    items: list,
    *,
    seed: str,
    counter_id: str,
    image_set_id: str,
    shuffled_at: str | None = None,
) -> dict:
    order = permute_committed(items, seed)
    ids = [_item_id(x) for x in order]
    return {
        "record": {
            "@type": "ZTE.VirtualShuffle",
            "image_set_id": image_set_id,
            "counter_id": counter_id,
            "seed": seed,
            "order": ids,
            "order_sha256": canonical_sha256(ids),
            "shuffled_at": shuffled_at or utc_now(),
        },
        "items": order,
    }


def _item_id(item: object) -> str:
    if isinstance(item, dict):
        return str(
            item.get("ballot_id")
            or item.get("png_sha256")
            or item.get("id")
            or ""
        )
    return str(item)
