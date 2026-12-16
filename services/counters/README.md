# Counters

**Why:** One binary is a vendor. Three independent stacks that read the same public occupancy PNGs are a detection. Classification must not live in a shared library.

First copy is **C++** (`cpp/zte-counter-cpp`). Go and Rust wait. Shared C++ LCD (file SHA-256 and rectangle copy) is not this slice.

This binary emits occupancy `ZTE.WireBallot` bits: each published oval is `mark` or `no_mark` from an inner-half ellipse fill versus the public `mark_fill_threshold` knob (start 0.10). Overvotes stay as bits. Vote-for-1 most-filled and NIST CVR/ERR wait. Write-in ovals are occupancy only; no handwriting read.

Build: `./services/counters/cpp/build.sh` (clang++ + zlib; cmake optional).

Harness: `pytest tests/harness/test_cpp_counter.py`.
