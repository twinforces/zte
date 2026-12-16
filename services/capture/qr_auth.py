"""Issued QR must verify. A second sheet with the same U is stuffing."""

from __future__ import annotations

from hopper import utc_now
from layout import style_page_hash
from qr_read import read_qr_payloads
from sheet_sign import public_key_from_hex, verify_sheet_payload


def bad_sheet_signature(
    png: bytes,
    book: dict,
    public_key_hex: str | None,
    *,
    png_sha256: str | None = None,
) -> dict | None:
    """None when the clerk did not pass a key, or every face verifies."""
    if not public_key_hex:
        return None
    key = public_key_from_hex(public_key_hex)
    payloads = read_qr_payloads(png, book)
    faces = book.get("faces") or []
    style_id = book.get("ballot_style_id") or ""
    for i, payload in enumerate(payloads):
        face = faces[i] if i < len(faces) else {}
        geom = style_page_hash(face) if face else ""
        sid = face.get("ballot_style_id") or style_id
        checked = verify_sheet_payload(payload, key, sid, geom)
        if not checked["ok"]:
            return {
                "@type": "ZTE.BadSheetSignature",
                "png_sha256": png_sha256 or "",
                "printed_code": checked.get("printed_code"),
                "code": checked.get("code"),
                "detected_at": utc_now(),
            }
    return None


def duplicate_sheet_event(
    commitments: list,
    printed_code: str,
    *,
    png_sha256: str | None = None,
) -> dict | None:
    for rec in commitments:
        if rec.get("pair_id") == printed_code:
            return {
                "@type": "ZTE.DuplicateSheetEvent",
                "printed_code": printed_code,
                "png_sha256": png_sha256 or "",
                "detected_at": utc_now(),
                "note": "same U already committed; stuffing or double print",
            }
    return None
