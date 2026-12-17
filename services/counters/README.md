# Counters

**Why:** One binary is a vendor. Three independent stacks that read the same public occupancy PNGs are a detection. Classification must not live in a shared library.

Copies: **C++**, **Go**, **Rust**. Boring Image Rectangles hashes stored file bytes and copies packed grayscale rectangles (`services/counters/boring-image-rectangles/`). Each occupancy binary has its own mark classifier. That library does not classify marks.

Occupancy `ZTE.WireBallot` bits versus the public `mark_fill_threshold` knob (start 0.10). C++ counts luma &lt; 128 in the inner half. Go averages darkness in a 0.6-radius ellipse. Rust takes the median darkness after shrinking the oval 7 px. Overvotes stay as bits unless geometry carries `vote_for`: then each binary applies most-filled (tie epsilon half the knob) on its own fill metric. Write-in ovals are occupancy only; no handwriting read.

Build: `./services/counters/cpp/build.sh`; `./services/counters/go/build.sh`; `./services/counters/rust/build.sh`.

Harness: `pytest tests/harness/test_cpp_counter.py tests/harness/test_go_counter.py tests/harness/test_rust_counter.py`.
