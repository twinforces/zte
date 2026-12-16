"""Lab poison stock: stuffed duplicate U, forged QR signature.

Not issued inventory. One pack, not a pile of one-off atoms. Detection is
capture’s job. A mulligan is still a government decision.
"""

from __future__ import annotations

import uuid

from layout import stamp_book
from sheet_sign import new_issue_key

DEFAULT_KINDS = ("duplicate_u", "bad_signature")


def _v4() -> str:
    return str(uuid.uuid4())


def poison_pack(
    style_book: dict,
    *,
    clone_printed: str,
    issue_key,
    kinds: list[str] | tuple[str, ...] | None = None,
) -> list[dict]:
    """Stamp a kitchen poison pile from one published style.

    duplicate_u reprints an already-issued U with the real issue key.
    bad_signature mints a fresh v4 and signs with a throwaway key.
    """
    kinds = tuple(kinds or DEFAULT_KINDS)
    out: list[dict] = []
    for kind in kinds:
        if kind == "duplicate_u":
            if not clone_printed:
                raise ValueError("duplicate_u needs an issued U to clone")
            book = stamp_book(style_book, clone_printed, issue_key=issue_key)
        elif kind == "bad_signature":
            book = stamp_book(style_book, _v4(), issue_key=new_issue_key())
        else:
            raise ValueError(f"unknown poison kind {kind}")
        out.append(
            {
                "kind": kind,
                "printed_code": book["printed_code"],
                "book": book,
                "payloads": [
                    face["barcode"]["payload"]
                    for face in book.get("faces") or []
                    if face.get("barcode")
                ],
            }
        )
    return out
