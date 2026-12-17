# 31 — Platform TLS reject-invalid

## Why

mTLS is Crypto Fairy plumbing (who may talk). If the library skips signature verification, a random box can **promote**. Apple Secure Transport did that for seventeen months with an extra `goto fail`. Happy-path handshake tests and NIST CAVP would not have caught it. The invariant is **invalid signatures fail**.

## What we run

`zte-ssl-platform` (Go) on each host:

- Valid local handshake must succeed.
- Tampered leaf signature must fail Go `crypto/tls`.
- When `openssl` is installed, `openssl verify` must fail the same cert.
- **C2SP Wycheproof** JSON (vendored) through Go `crypto/ecdsa` / `crypto/rsa` and `openssl dgst -verify`. `valid` must pass; `invalid` must fail.

JSON `@type` `ZTE.SslPlatform`. Exit 1 when `ok` is false. Operator note: [ssl-platform.md](../ops/ssl-platform.md).

## What this is not

Not compiling BoringSSL’s runner or OpenSSL’s own unit tests. Their **vectors** run on **this** `crypto/tls` and `libssl`. Not FIPS as a handshake test. Not store honesty. Not three checkers in three languages.
