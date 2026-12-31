# CDF, logs, and barcodes (public booklet)

**Why:** Unisyn publishes a public TDP volume on logs, barcodes, and common data format. Confidential install books stay off this tree. This booklet is the public map.

## Common data format

NIST JSON only on CQRS: VRI, ERR v2, CVR, EEL, Ballot Definition. XML/XSD is not an endpoint. [03-nist-cdf-profile.md](../architecture/03-nist-cdf-profile.md), [REFERENCES.md](../sources/REFERENCES.md).

## Logs

Election-meaningful events are NIST EEL. Ops 5xx are GELF to Graylog (`LogDriver`). Handlers do not import Graylog. Paths and voter ids stay off the line. [12-observability.md](../architecture/12-observability.md).

## Barcodes

Style ink Data Matrix is `style_id/p{page}` (press form code). Overlay QR is signed `{U}/p{page}`. Human identity strip is precinct and election text on the same face. VVSG wants barcode vs readable content auditable. Layout test: `test_form_code_is_style_ink_not_overlay`. Do not put a voter on the barcode.
