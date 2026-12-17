"""In-process set of revoked PIV ids. Membership is the hot check; miss is No.

TTL rebuilds from the ledger/CRL. RevokeHardwareKey also remember()s immediately
so this process does not wait out the TTL. Other nodes wait until refresh.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable, Iterable


def ttl_seconds() -> float:
    raw = os.environ.get("ZTE_REVOKE_CACHE_TTL_SECONDS", "5")
    try:
        n = float(raw)
    except ValueError:
        return 5.0
    if n <= 0:
        return 5.0
    return n


class RevokedCache:
    def __init__(
        self,
        ttl: float = 5.0,
        loader: Callable[[], Iterable[str]] | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.ttl = ttl
        self._loader = loader
        self._clock = clock or time.monotonic
        self._ids: set[str] = set()
        self._loaded_at: float | None = None
        self._lock = threading.Lock()

    def remember(self, key_id: str) -> None:
        if not key_id:
            return
        with self._lock:
            self._ids.add(key_id)

    def contains(self, key_id: str) -> bool:
        if not key_id:
            return False
        with self._lock:
            self._refresh_locked()
            return key_id in self._ids

    def _refresh_locked(self) -> None:
        now = self._clock()
        if self._loaded_at is not None and (now - self._loaded_at) < self.ttl:
            return
        if self._loader is not None:
            self._ids = set(self._loader())
        self._loaded_at = now
