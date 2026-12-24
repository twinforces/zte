"""Rate-limit the voter ↔ sheet-U join.

Mail is a receipt the seller already holds. In-person U is random at the
door, so a toxic office outs someone only after the fact: voter→U
(RecordBallotIssued) plus U→scan (ImageSet). Close uses that join for
counts, not marks. The named join query is the shopping list; a throttle
makes a precinct dump DETECTED.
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
