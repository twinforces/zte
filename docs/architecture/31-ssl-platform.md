# 31 — Platform TLS reject-invalid

## Why

mTLS is Crypto Fairy plumbing (who may talk). If the library skips signature verification, a random box can **promote**. Apple Secure Transport did that for seventeen months with an extra `goto fail`. Happy-path handshake tests and NIST CAVP would not have caught it. The invariant is **invalid signatures fail**.

## What we run

`zte-ssl-platform` (Go orchestrator) on each host:

- Valid local handshake must succeed; tampered leaf must fail **Go `crypto/tls`**.
- Sibling `zte-ssl-platform-rust`: same two checks on **rustls/ring** (not OS SSL).
- When `openssl` is installed, `openssl verify` must fail the tampered cert. That is **Python `ssl` / libssl**.
- **C2SP Wycheproof** through Go crypto, rustls/ring, and OpenSSL. `valid` must pass; `invalid` must fail.

JSON `@type` `ZTE.SslPlatform`. Exit 1 when `ok` is false. Operator note: [ssl-platform.md](../ops/ssl-platform.md).

## What this is not

Not compiling BoringSSL’s runner or OpenSSL’s own unit tests. Their **vectors** run on **this** `crypto/tls`, **rustls/ring**, and **libssl**. Not FIPS as a handshake test. Not store honesty. One operator command, two language implementations plus OS OpenSSL.
