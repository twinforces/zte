"""Canary bind: SHA-256(C || U), never store C or U on the claim."""

from __future__ import annotations

import hashlib

BIND_DOMAIN = b"ZTE.CanaryBind\n"
COUPON_DOMAIN = b"ZTE.CanaryCoupon\n"


def checksum_id(coupon_c: str, printed_code: str) -> str:
    h = hashlib.sha256()
    h.update(BIND_DOMAIN)
    h.update(coupon_c.encode("utf-8"))
    h.update(printed_code.encode("utf-8"))
    return h.hexdigest()


def coupon_sha256(coupon_c: str) -> str:
    h = hashlib.sha256()
    h.update(COUPON_DOMAIN)
    h.update(coupon_c.encode("utf-8"))
    return h.hexdigest()
