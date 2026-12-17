# Operator note — TLS library on this box

## Why

A completed handshake is not a test. Apple `goto fail` (CVE-2014-1266) returned success without checking the Server Key Exchange signature. Happy-path TLS, and FIPS CAVP algorithm vectors, both still pass that class of bug. Before you trust mTLS as “who may talk,” this **platform** must **reject an invalid signature**.

NSA does not ship that suite. This binary is the office check. It runs **C2SP Project Wycheproof** through **this host’s** Go `crypto/tls` (not OS SSL), **rustls/ring** (not OS SSL), and `openssl dgst -verify` when present. **Python `ssl` is OpenSSL** — that is the OS/`libssl` object, not a fourth stack. Vendored vectors: `services/ssl-platform/go/testdata/wycheproof/` (Apache-2.0).

mTLS still does not make a blessed node honest. This only says verification is not skipped.

## When

- First boot of a registration, capture, counting, or Fabric host.
- After an OS or `libssl` / Go / rustls patch.
- Before you point precinct software at a new peer URL.

Cron is fine. Exit 1 pages. Do not skip because last month was green.

## Run

From the ZTE tree (Go toolchain on the box, same as `zte-ledger-audit`):

```sh
/bin/sh services/ssl-platform/go/build.sh
./services/ssl-platform/go/build/zte-ssl-platform
```

`build.sh` also builds `zte-ssl-platform-rust` when `cargo` is on PATH. One operator command. JSON `rustls` is that sibling (provider `rustls/ring`).

Exit **0** and `"ok": true` means:

1. A **valid** TLS 1.2 handshake with this box’s **Go** `crypto/tls` succeeds (otherwise the reject test is noise).
2. The same stack **refuses** a leaf whose signature bytes were flipped.
3. If `openssl` is on `PATH`, `openssl verify` also **refuses** that tampered cert (**Python `ssl`**, curl, anything linked to libssl).
4. If the rustls binary is present, the same handshake + Wycheproof pass on **ring**, not libssl.
5. Wycheproof: every `valid` vector verifies; every `invalid` vector is rejected. `acceptable` is skipped. JSON `wycheproof` is Go+OpenSSL; rustls has its own copy.

Exit **1** is DETECTED (`ZTE.SslPlatform`, `"ok": false`). Do not enroll MSP TLS or open election-night ports until it is 0.

Exit **2** is the checker itself broken. Same rule: do not paper over it.

## What this is not

- Not a FIPS 140 / CMVP sticker. Those test AES and ECDSA when you call them. `goto fail` never called them.
- Not every Wycheproof file (curves, P-1363, AEAD). P-256 ECDSA and RSA-2048 PKCS#1 SHA-256 are the TLS-shaped slice on this box. Add files under `testdata/wycheproof/` when a new stack needs them.
- Not “the peer is honest.” Store-drift and command×PIV still apply ([ledger-audit.md](ledger-audit.md)).
- Not a license to set skip-verify in our code. There is no skip-verify flag in ZTE HTTP.

## Three languages

One operator binary. Go `crypto/tls` and rustls/ring are **different libraries**, not the OS. Python is OS OpenSSL. Fabric `peer` is Go TLS. Production HTTP is Go and (when TLS is on the port) rustls. Hosts that ship the Rust HTTP must have `"rustls": { "present": true, "ok": true }`. Prototype/Python hosts must have OpenSSL reject-invalid.
