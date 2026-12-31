# Hardware inventory (CM-8 / VVSG 14.3-C)

**Why:** Election integrity observers need the required equipment and firmware report. Election managers treat it as busy work. The leftover of a walk during the election should *be* the report. SNMP cannot read firmware on many printers. OCR of glass is a lie channel.

**How:** A clerk types allowlisted about-box fields on `/official/hardware` (phone browser, rear camera). Empty firmware is Don't Know, not a failed gather. The photo is hashed (`png_sha256`) and stored as evidence on `RecordObservedConfig`; the pixels are not OCR'd. Public `GET /queries/HardwareInventory` maps those probes to VVSG 2.0 14.3-C / 3.2-E columns and NIST SP 800-53 CM-8 / CM-2 / CM-3. First walk versus empty expected stays `disagreed` until **Accept this config**. Distinct from `CardInventory` (totes / unique U). Software identification hex is `SignedHashValidation`, not this BOM. No SNMP SET. Native iOS SKU later.
