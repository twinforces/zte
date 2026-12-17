# Project Wycheproof (C2SP)

Not our tests. Public vectors that catch signature-verify bugs the happy path misses.

- Upstream: https://github.com/C2SP/wycheproof
- Commit: `cb2308fa39a7451e03405ef4796d62dc9924d82d` (2026-12-14)
- License: Apache-2.0 (`LICENSE` in this directory)
- Files: `testvectors_v1/ecdsa_secp256r1_sha256_test.json`, `testvectors_v1/rsa_signature_2048_sha256_test.json`

`valid` must verify. `invalid` must fail. `acceptable` (BER / weak params) is skipped, not a platform fail.
