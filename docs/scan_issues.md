# Pretend platen mistakes

**Why:** A skip-scan lab that only feeds perfect occupancy paint never exercises the fiducial path. Real glass is crooked and sometimes upside down.

**What:** `abuse_scan` puts the sheet on a white bed, rotates −10..+10°, and half the time feeds it 180°. It does not mirror left-right (that would swap the square and the circle). `canonicalize_png` maps the result back onto the published letter. Overlay strip (`canonicalize_then_strip`) runs **after** that warp so QR boxes are style-grid, not platen pixels.

**How:** `services/capture/scan_issues.py`. Seed is `zte-scan:{ballot_id}` so a rerun is the same crooked sheet. Tests: `tests/harness/test_scan_issues.py`.
