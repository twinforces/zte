# Lane 2026 ballot pages

**What:** Nested static pages under `docs/demo/lane/` for the May primary and November general.

**Why:** A county proof is a catalog. Dumping every letter face (or 196 primary races) on the hub is unreadable. Clerks and visitors pick a place, then a party when Oregon’s closed primary splits the sheet.

**How:** `python3 scripts/write_lane_gallery.py` reads the vendored E-019 layout text and writes `index.html`, precinct pages, and `pe26-catalog.html` (outline, no images). `group_contests` in `primary_style.py` is the same nest as the Create desk.
