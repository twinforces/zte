# Virtual Lane election

**Why:** Prove the occupancy path without a scanner. The kitchen platen is optional once styles, a fake roll, oval paint, stray scrub, and the virtual shuffler exist. A clerk demo should fail in software before anyone buys ADF time.

**What:** Comic-book voters round-robin onto the four Lane County E-019 precinct styles. Each voter gets a random-looking U and a deterministic mark set. One sheet is scribbled outside the ovals, recorded as a stray. Each face is then a pretend platen scan: skew −10..+10° and a coin-flip 180° feed, then `canonicalize_png` before occupancy. Sheets are Fisher–Yates shuffled with `zte-count:` seeds, then Go and Rust counters read the straightened PNGs.

**How:** `python3 scripts/virtual_election.py` (`--limit`, `--out`). Gallery faces: `--demo-shots` writes a handful of filled PNGs under `docs/demo/shots/marked-*.png`. Pytest: `tests/harness/test_virtual_election.py`. Logic: `services/counting/virtual_election.py`. Scan is skipped on purpose; this is not a dual-scan test.
