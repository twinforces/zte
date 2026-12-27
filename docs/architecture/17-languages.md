# 17 — Languages, many implementations

## Why

It is a **table stake** that every component can have **as many independent implementations as possible**, in as many languages as possible. A single blessed stack is how a bug becomes an election. Protocols and DTOs are language-independent. Drivers exist because not every dependency (Hyperledger Fabric chaincode, some scanners) exists in every language.

Local preference for **tests on a Mac**: **Python** (pytest, Playwright). That is the harness, not a ban on other servers.

Practical Mac-runnable first implementations: Python, Go, Rust, C++ (Apple clang), JavaScript/Node, Swift, Kotlin/JVM. Fabric adapters will follow whatever Fabric actually ships (Go/Java/JavaScript chaincode), still behind `LedgerDriver`.

## Preference order (when we write the first copy)

1. **C++** as Boring Image Rectangles: SHA-256 of **stored file bytes** and selection-region geometry. Not JPEG decode, not PNG decode, not mark classification. Scanner JPEG becomes PNG in capture. Bit-identical hashing is of the stored object, not a shared rasterizer.
2. **Go**
3. **Rust**
4. **Python** (harness, Playwright, synthetic data, Jepsen-style driver tests). Not the language for a network service that has to sit under load.
5. **JavaScript** (web React + Tailwind View and ViewModel).

**Swift** for iOS View. **Kotlin** for Android View.

A second implementation of the same driver in another language is a feature. It is not "the Python one is unofficial."

## Triple counters

Independent codebases, in order: **C++**, **Go**, **Rust**. They consume the same published image set and emit NIST CVR + ERR hashes. They may call **Boring Image Rectangles** (C++) only for hashing stored files and rectangle math if that library contains **no mark classification and no image codec**. Classification stays inside each counter. JPEG from a platen is capture’s problem. Additional counters in other languages are welcome if they pass the public suite.

Occupancy CLIs: C++, Go, and Rust under `services/counters/`. They emit `ZTE.WireBallot` bits, not CVR yet. Boring Image Rectangles: `services/counters/boring-image-rectangles/` SHA-256 of stored file bytes and packed-gray rectangle copy (CommonCrypto on Darwin, libcrypto on Linux). `pytest tests/harness/test_boring_image_rectangles.py`.

Network services under load are Go and Rust. They keep the same feature set, including the Timer (`GET /metrics`). Python is tests only (pytest, Playwright). FastAPI `app.py` files are the original prototype, not production HTTP. Fabric talks only through `LedgerDriver` (pluggable ink; Fabric is the first impl). Dual-scan/OpenCV/eSCL, print PNG/PDF, and occupancy-tamper mutation stay on the prototype/harness. The election-day load cannon is Go (`services/load/go/`, `zte-load`); one generator, not a second implementation. The ledger store auditor is Go (`services/ledger-audit/go/`, `zte-ledger-audit`); one verifier of command journal vs store, not a third policy engine. The TLS platform check is Go plus a rustls sibling (`services/ssl-platform/`, `zte-ssl-platform`); invalid signatures must fail on Go `crypto/tls`, rustls/ring, and OpenSSL (Python). Counting CQRS: `services/counting/http-go/` and `http-rust/` (occupancy, shuffle, write-ins). Voter list: `services/registration/http-go/` and `http-rust/` (roll, canaries, election definition). Scanning: `services/capture/http-go/` and `http-rust/` (hopper, door logs, `CommitImagePair` on supplied wires, publish). Audit: `services/audit/http-go/` and `http-rust/` (observer index, RLA draw). `pytest tests/harness/test_counting_http_go.py tests/harness/test_registration_http_native.py tests/harness/test_capture_http_native.py tests/harness/test_audit_http_native.py tests/harness/test_timer_polyglot.py`.

## Mobile

Fully native. **No React Native. No Flutter.**

- iOS: Swift UI. M-V-VM. Models speak the CQRS documents (JSON).
- Android: **Kotlin** UI. Same ViewModels-at-the-JSON-edge. Boring Image Rectangles via JNI only for shared non-UI (hash, region geometry).

Shared **codebase** in the old RN sense is rejected. Shared **contracts** (OpenAPI, JSON Schema, ViewModel test vectors in Python) are required so the two native apps cannot drift on ACK semantics.

## Web and console

React + Tailwind. Official console may be the same web stack with PIV/WebAuthn, or a native sibling later. Not chosen beyond "not Electron wrapping RN."
