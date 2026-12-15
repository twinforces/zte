# ImagingDriver

## Why

A scanner that returns totals cannot be audited against paper independently. This port is a camera. Any sheet-fed document scanner that meets the 300 dpi qualification floor in [19-wire-ballot.md](../../architecture/19-wire-ballot.md) may implement it. Counting is not this port.

## Contract

- `emit_image` returns `ZTE.ImageCapture`: PNG bytes (or object-store id after ingest), `device_id`, `captured_at` (UTC ISO-8601), `png_sha256`, `content_type=image/png`.
- Dual scanners are two instances (`scanner_role` a|b, shared `pair_id`).
- **Forbidden:** NIST CVR, ERR contest results, voter ids, "is_test" flags.

Red-team twin: wrong timestamp, JPEG labeled as PNG, extra interpretation fields.
