# Virtual Lane election

**Why:** Prove the occupancy path without a scanner. The kitchen platen is optional once styles, a fake roll, oval paint, stray scrub, and the virtual shuffler exist. A clerk demo should fail in software before anyone buys ADF time. Door logs and dual-commit should fail in software before anyone stands a precinct.

**What:** Comic-book voters round-robin onto the four Lane County E-019 precinct styles. Each voter gets a random-looking U and a deterministic mark set. One sheet is scribbled outside the ovals, recorded as a stray. Each face is then a pretend platen scan: skew −10..+10° and a coin-flip 180° feed, then `canonicalize_png` before occupancy. Sheets are Fisher–Yates shuffled with `zte-count:` seeds, then Go and Rust counters read the straightened PNGs.

`--plumbing` also posts `RegisterVoter` (demo felon / PO-box oracles, 3-of-5, one pending), `RecordCheckIn` / `RecordBallotIssued` for eligible people, one walkaway, two-camera `CommitImagePair`, `PublishImages`, `RecordVirtualShuffle`, and C++/Go/Rust `RecordCounterReport`. Ineligible names never get a U.

**How:** `python3 scripts/virtual_election.py` (`--limit`, `--out`, `--plumbing`). Gallery faces: `--demo-shots` writes a handful of filled PNGs under `docs/demo/shots/marked-*.png`. Pytest: `tests/harness/test_virtual_election.py` and `tests/harness/test_virtual_plumbing.py`. Logic: `services/counting/virtual_election.py`, `virtual_plumbing.py`. Occupancy-only still skips capture HTTP; `--plumbing` is not a live Fabric cluster.
