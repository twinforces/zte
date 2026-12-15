# 25 — Official keys (FIPS 201 PIV)

## Why

Officials are not a shared password. A hardware token holds a private key. **Biometrics (or PIN) unlock the token**, they are not the identity the ledger stores. The ledger stores that a PIV credential signed a fact.

This started from "whatever the Department of Defense (DoD) does." We are human-factors people, not hardware cryptographers. After enough token crackage in the wild, **National Security Agency (NSA) hardware evaluation** of the physical token is the bar we want, not a clever Membership Service Provider (MSP) story.

YubiKey 5 FIPS is one **token that speaks PIV**. It is not a Fabric feature. Hyperledger Fabric MSP/CA is the same *idea* (known enrolled identities, certificates) on the ledger adapter. The DoD/[HSPD-12](https://www.dhs.gov/homeland-security-presidential-directive-12) card is also PIV. Same standard, different plastic.

## Standard

Use **[FIPS 201-3](https://doi.org/10.6028/NIST.FIPS.201-3)** Personal Identity Verification (PIV), the HSPD-12 / [NIST SP 800-73-5](https://doi.org/10.6028/NIST.SP.800-73pt1-5) card interface family. That is the DoD Common Access Card (CAC) class of credential, without requiring an actual CAC. Prefer tokens and cards that have been through NSA hardware evaluation (or the current DoD-approved PIV product list). We do not invent a custom writer protocol.

- Protocol on the token: **PIV** ([FIDO2](https://fidoalliance.org/fido2/) [WebAuthn](https://www.w3.org/TR/webauthn-2/) is acceptable where PIV is impractical in a browser, same enrolled `key_id`).
- Unlock: PIN or biometric on the token. Software never sees the raw private key.
- Roles: official, auditor, observer as ledger facts (`ZTE.HardwareKeyEnrollment`). Enrollment is 3-of-5, not a clerk with a USB pile.

## What this is not

- Not "Fabric requires YubiKey." `LedgerDriver` takes an enrolled `actor_key_id`. Fabric maps that to an MSP identity if the adapter is Fabric; DuckDB fake maps it to a row.
- Not a voter login method. Ordinary personal view is not official signing.
- Not a canary meter. Precinct envelopes are physical. See [23-canary-oracle.md](23-canary-oracle.md).

## Sources

- NIST FIPS 201-3, *Personal Identity Verification (PIV)*: [DOI](https://doi.org/10.6028/NIST.FIPS.201-3), [PDF](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.201-3.pdf).
- NIST SP 800-73-5, *Interfaces for Personal Identity Verification*: [DOI](https://doi.org/10.6028/NIST.SP.800-73pt1-5).
- Homeland Security Presidential Directive 12 (Aug. 27, 2004): [DHS](https://www.dhs.gov/homeland-security-presidential-directive-12).
- W3C Web Authentication Level 2: <https://www.w3.org/TR/webauthn-2/>.
- Catalog: [REFERENCES.md](../sources/REFERENCES.md).
