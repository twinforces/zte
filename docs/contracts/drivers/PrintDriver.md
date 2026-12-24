# PrintDriver

## Why

A printer that invents a second typesetter is a second election. This port submits the **already painted** letter PDF (cached style page + overlay `U`/QR). It does not layout. It does not tally.

Live impl is **IPP / AirPrint** via CUPS on the laptop (`lp` / `lpstat`). Device IPP may use XML. CQRS stays JSON. Do not speak SOAP to the clerk API.

## Contract

- `list_printers` → `{id, name, uri, airprint}` (CUPS queues). Tests inject a memory queue.
- `submit_pdf(printer_id, pdf_bytes, job_name)` → `{job_id, printer_id, pdf_sha256, pages}`. PDF is one page per ballot face, 300 dpi letter. Kitchen jobs are the **composite** (style + overlay). Shop shells use `paint_style_pdf` / `paint_overlay_pdf`; this port does not RIP them together. Not the stacked clerk-preview PNG.
- **Forbidden:** sending HTML/CSS as the geometry; a vendor “ballot print” API that returns contest totals; silently reprinting a different `U`.

Red-team twin: wrong tray, JPEG labeled as PDF, a queue that is not AirPrint claimed as official stock.

Physical CUPS is opt-in (`ZTE_PRINT=cups`). Harness default is `MemoryPrintDriver` so pytest never spools paper.

Meters wrap the port as `submit_pdf.PrintDriver` / `list_printers.PrintDriver` (`ObservedPrintDriver`). Submit failures also `count(submit_pdf.PrintDriver.error)`. Registration `create_app` installs that wrap. Job ids, printer ids, and PDF hashes are not tags.
