"""Lab feeder: permute PNG pages, then emit as camera images.

This is not the precinct hopper. Hands still shuffle paper into the ADF.
This is not the counting-slice virtual shuffler (that permutes committed
images for each CounterDriver). Lab tests need a random feed without a motor.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from object_store import MemoryObjectStore, sha256_hex


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def permute(items: list, seed: str) -> list:
    """Fisher–Yates with SHA-256(seed:i). Same seed, same order."""
    out = list(items)
    n = len(out)
    for i in range(n - 1, 0, -1):
        digest = hashlib.sha256(f"{seed}:{i}".encode("utf-8")).digest()
        j = int.from_bytes(digest[:8], "big") % (i + 1)
        out[i], out[j] = out[j], out[i]
    return out


class LabHopperImagingDriver:
    """ImagingDriver that pops shuffled PNG pages. No contest totals."""

    def __init__(
        self,
        pages: list[bytes] | None = None,
        *,
        device_id: str = "lab-hopper",
        store: MemoryObjectStore | None = None,
        scanner_role: str = "a",
        pair_id: str = "lab-pair",
    ) -> None:
        self.device_id = device_id
        self.scanner_role = scanner_role
        self.pair_id = pair_id
        self.store = store or MemoryObjectStore()
        self._queue: list[bytes] = list(pages or [])
        self.seed: str | None = None

    def load(self, pages: list[bytes]) -> None:
        self._queue = list(pages)
        self.seed = None

    def shuffle(self, seed: str) -> list[str]:
        self.seed = seed
        self._queue = permute(self._queue, seed)
        return [sha256_hex(p) for p in self._queue]

    def remaining(self) -> int:
        return len(self._queue)

    def emit_image(self) -> dict | None:
        if not self._queue:
            return None
        png = self._queue.pop(0)
        if not png.startswith(b"\x89PNG"):
            raise ValueError("lab hopper only emits PNG")
        digest = self.store.put(png)
        return {
            "@type": "ZTE.ImageCapture",
            "device_id": self.device_id,
            "captured_at": utc_now(),
            "png_sha256": digest,
            "object_store_id": digest,
            "content_type": "image/png",
            "pair_id": self.pair_id,
            "scanner_role": self.scanner_role,
        }


class ObservedImagingDriver:
    """Meter identity is method.ImagingDriver. Digests and device ids are not tags."""

    def __init__(self, inner: Any, obs: Any) -> None:
        object.__setattr__(self, "inner", inner)
        object.__setattr__(self, "obs", obs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def __setattr__(self, name: str, value: Any) -> None:
        if name in ("inner", "obs"):
            object.__setattr__(self, name, value)
            return
        setattr(self.inner, name, value)

    def emit_image(self) -> dict | None:
        try:
            with self.obs.time("emit_image.ImagingDriver"):
                return self.inner.emit_image()
        except Exception:
            self.obs.count("emit_image.ImagingDriver.error", 1)
            raise

    def capabilities(self) -> dict:
        try:
            with self.obs.time("capabilities.ImagingDriver"):
                return self.inner.capabilities()
        except Exception:
            self.obs.count("capabilities.ImagingDriver.error", 1)
            raise


def observe_imaging(inner: Any, obs: Any) -> Any:
    if isinstance(inner, ObservedImagingDriver):
        return inner
    return ObservedImagingDriver(inner, obs)
