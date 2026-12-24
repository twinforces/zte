"""HTTP rate-limit on the voter ↔ sheet-U join. Not a ledger property.

A blockchain replicates facts to every peer. It cannot enforce a read
quota: whoever has the blocks has the join. Do not write voter→U onto
IssuedSheet. This gate is capture's working-set console, same class as
the canary envelope versus chaincode coupons.
"""

from __future__ import annotations

import time

DEFAULT_LIMIT = 8
WINDOW_SECONDS = 3600


class JoinThrottle:
    """Per-actor hits inside a sliding hour. Limit is a governance knob."""

    def __init__(self, *, limit: int = DEFAULT_LIMIT, now=None) -> None:
        self.limit = int(limit)
        self._now = now or time.time
        self._hits: dict[str, list[float]] = {}

    def allow(self, actor: str, *, at: float | None = None) -> tuple[bool, int]:
        key = (actor or "").strip()
        t = float(self._now() if at is None else at)
        prior = [h for h in self._hits.get(key, []) if t - h < WINDOW_SECONDS]
        if len(prior) >= self.limit:
            self._hits[key] = prior
            return False, len(prior)
        prior.append(t)
        self._hits[key] = prior
        return True, len(prior)


def find_issued(issued: list[dict], key: str) -> dict | None:
    needle = (key or "").strip()
    if not needle:
        return None
    for row in reversed(issued):
        if str(row.get("printed_code") or "") == needle:
            return row
        if str(row.get("person_id") or "") == needle:
            return row
    return None
