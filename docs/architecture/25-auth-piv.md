# 25 — Official keys (FIPS 201 PIV)

## Why

Officials are not a shared password. A hardware token holds a private key. **Biometrics (or PIN) unlock the token**, they are not the identity the ledger stores. The ledger stores that a PIV credential signed a fact.

This started from "whatever the Department of Defense (DoD) does." We are human-factors people, not hardware cryptographers. After enough token crackage in the wild, **National Security Agency (NSA) hardware evaluation** of the physical token is the bar we want, not a clever Membership Service Provider (MSP) story.

YubiKey 5 FIPS is one **token that speaks PIV**. It is not a Fabric feature. Hyperledger Fabric MSP/CA is the same *idea* (known enrolled identities, certificates) on the ledger adapter. The DoD/HSPD-12 card is also PIV. Same standard, different plastic.

## Standard

Use **FIPS 201** Personal Identity Verification (PIV), the HSPD-12 / NIST SP 800-73 card interface family. That is the DoD Common Access Card (CAC) class of credential, without requiring an actual CAC. Prefer tokens and cards that have been through NSA hardware evaluation (or the current DoD-approved PIV product list). We do not invent a custom writer protocol.

- Protocol on the token: **PIV** (FIDO2 WebAuthn is acceptable where PIV is impractical in a browser, same enrolled `key_id`).
- Unlock: PIN or biometric on the token. Software never sees the raw private key.
- Roles: official, auditor, observer as ledger facts (`ZTE.HardwareKeyEnrollment`). Enrollment is 3-of-5, not a clerk with a USB pile.

## What this is not

- Not "Fabric requires YubiKey." `LedgerDriver` takes an enrolled `actor_key_id`. Fabric maps that to an MSP identity if the adapter is Fabric; DuckDB fake maps it to a row.
- Not a voter login method. Ordinary personal view is not official signing.
- Not a canary meter. Precinct envelopes are physical. See [23-canary-oracle.md](23-canary-oracle.md).
