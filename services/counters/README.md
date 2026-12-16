# Counters

**Why:** One binary is a vendor. Three independent stacks that read the same public occupancy PNGs are a detection. Classification must not live in a shared library.

Copies so far: **C++** (`cpp/zte-counter-cpp`) and **Go** (`go/zte-counter-go`). Rust waits. Shared C++ LCD (file SHA-256 and rectangle copy) is not this slice. Each binary has its own mark classifier.

Occupancy `ZTE.WireBallot` bits: each published oval is `mark` or `no_mark` versus the public `mark_fill_threshold` knob (start 0.10). C++ counts luma &lt; 128 in the inner half. Go averages darkness in a 0.6-radius ellipse. Overvotes stay as bits. Vote-for-1 most-filled and NIST CVR/ERR wait. Write-in ovals are occupancy only; no handwriting read.

Build: `./services/counters/cpp/build.sh`; `./services/counters/go/build.sh`.

Harness: `pytest tests/harness/test_cpp_counter.py tests/harness/test_go_counter.py`.
