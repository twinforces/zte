# ImagingDriver

## Why

A scanner that returns totals cannot be audited against paper independently. This port is a camera. Any sheet-fed document scanner that meets the 300 dpi qualification floor in [19-wire-ballot.md](../../architecture/19-wire-ballot.md) may implement it. Counting is not this port.

**Live impl:** [eSCL](https://mopria.org/mopria-escl-specification) / AirScan (`services/capture/escl.py`). Device HTTP+XML. Stored object is PNG. The device is not the ICD: Epson leftover jobs stay `Processing` until DELETE; follow the box. Tests use `LabHopperImagingDriver`. [TWAIN Direct](https://twaindirect.org/) (`services/capture/twain.py`, HTTPS JSON, `ZTE_TWAIN_URL`) is a twin. IPP Scan ([PWG 5100.17](https://ftp.pwg.org/pub/pwg/candidates/cs-ippscan10-20140918-5100.17.pdf), `services/capture/ipp_scan.py`, `ZTE_IPP_SCAN_URL`) is a twin. Device `application/ipp` is not CQRS. Registration does not speak to scanners. Sources: [REFERENCES.md](../../sources/REFERENCES.md).

## Contract

- `emit_image` returns `ZTE.ImageCapture`: PNG bytes (or object-store id after ingest), `device_id`, `captured_at` (UTC ISO-8601), `png_sha256`, `content_type=image/png`.
- Dual scanners are two instances (`scanner_role` a|b, shared `pair_id`).
- **Forbidden:** NIST CVR, ERR contest results, voter ids, "is_test" flags.

Red-team twin: wrong timestamp, JPEG labeled as PNG, extra interpretation fields.

Meters wrap the port as `emit_image.ImagingDriver` / `capabilities.ImagingDriver` (`ObservedImagingDriver`). Emit failures also `count(emit_image.ImagingDriver.error)`. Capture `create_app` installs that wrap. Digests, device ids, and pair ids are not tags.
