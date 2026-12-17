# Operator note — TLS library on this box

## Why

A completed handshake is not a test. Apple `goto fail` (CVE-2014-1266) returned success without checking the Server Key Exchange signature. Happy-path TLS, and FIPS CAVP algorithm vectors, both still pass that class of bug. Before you trust mTLS as “who may talk,” this **platform** must **reject an invalid signature**.

NSA does not ship that suite. This binary is the office check. It also runs **C2SP Project Wycheproof** vectors (ECDSA P-256 SHA-256 and RSA-2048 SHA-256 PKCS#1) through **this host’s** Go `crypto` and, when present, `openssl dgst -verify`. Those are other people’s tests. We do not reimplement them. Vendored under `services/ssl-platform/go/testdata/wycheproof/` (Apache-2.0).

mTLS still does not make a blessed node honest. This only says verification is not skipped.

## When

- First boot of a registration, capture, counting, or Fabric host.
- After an OS or `libssl` / Go runtime patch.
- Before you point precinct software at a new peer URL.

Cron is fine. Exit 1 pages. Do not skip because last month was green.

## Run

From the ZTE tree (Go toolchain on the box, same as `zte-ledger-audit`):

```sh
/bin/sh services/ssl-platform/go/build.sh
./services/ssl-platform/go/build/zte-ssl-platform
```

Exit **0** and `"ok": true` means:

1. A **valid** TLS 1.2 handshake with this box’s **Go** `crypto/tls` succeeds (otherwise the reject test is noise).
2. The same stack **refuses** a leaf whose signature bytes were flipped.
3. If `openssl` is on `PATH`, `openssl verify` also **refuses** that tampered cert (Python / curl / anything linked to libssl).
4. Wycheproof: every `valid` vector verifies; every `invalid` vector is rejected. `acceptable` (BER / weak params) is skipped. JSON object `wycheproof`.

Exit **1** is DETECTED (`ZTE.SslPlatform`, `"ok": false`). Do not enroll MSP TLS or open election-night ports until it is 0.

Exit **2** is the checker itself broken. Same rule: do not paper over it.

## What this is not

- Not a FIPS 140 / CMVP sticker. Those test AES and ECDSA when you call them. `goto fail` never called them.
- Not every Wycheproof file (curves, P-1363, AEAD). P-256 ECDSA and RSA-2048 PKCS#1 SHA-256 are the TLS-shaped slice on this box. Add files under `testdata/wycheproof/` when a new stack needs them.
- Not “the peer is honest.” Store-drift and command×PIV still apply ([ledger-audit.md](ledger-audit.md)).
- Not a license to set skip-verify in our code. There is no skip-verify flag in ZTE HTTP.

## Three languages

One Go checker. Fabric `peer` is Go TLS. ZTE production HTTP is Go and Rust (rustls). If this host also runs the FastAPI prototype or OpenSSL-linked tools, `openssl` must be present and the `openssl` object in the JSON must show `invalid_signature_rejected: true`. Do not build three platform checkers.
