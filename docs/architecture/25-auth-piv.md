# 25 — Official keys (FIPS 201 PIV)

## Why

Officials are not a shared password. A hardware token holds a private key. **Biometrics (or PIN) unlock the token**, they are not the identity the ledger stores. The ledger stores that a PIV credential signed a fact.

This started from "whatever the Department of Defense (DoD) does." We are human-factors people, not hardware cryptographers. After enough token crackage in the wild, **National Security Agency (NSA) hardware evaluation** of the physical token is the bar we want, not a clever Membership Service Provider (MSP) story.

YubiKey 5 FIPS is one **token that speaks PIV**. It is not a Fabric feature. Hyperledger Fabric MSP/CA is the same *idea* (known enrolled identities, certificates) on the ledger adapter. The DoD/[HSPD-12](https://www.dhs.gov/homeland-security-presidential-directive-12) card is also PIV. Same standard, different plastic.

## Standard

Use **[FIPS 201-3](https://doi.org/10.6028/NIST.FIPS.201-3)** Personal Identity Verification (PIV), the HSPD-12 / [NIST SP 800-73-5](https://doi.org/10.6028/NIST.SP.800-73pt1-5) card interface family. That is the DoD Common Access Card (CAC) class of credential, without requiring an actual CAC. Prefer tokens and cards that have been through NSA hardware evaluation (or the current DoD-approved PIV product list). We do not invent a custom writer protocol.

- Protocol on the token: **PIV**. Phone/browser **passkeys** are a later adapter (placeholder below), same enrolled `key_id`.
- Ballot **issue** signatures (QR authenticity) are the same class of key later. The harness currently uses in-process Ed25519 (`IssueBallotSheet`) labeled PLACEHOLDER, not PIV.
- Unlock: PIN or biometric on the token. Software never sees the raw private key.
- Roles: officialdom (`official`, `clerk`, `registrar`, `internal_oracle`, `board`, `endorser`, `auditor`) plus edge roles (`precinct`, `party`, `canary`, `observer`, `external_oracle`) as ledger facts (`ZTE.HardwareKeyEnrollment`). `oracle` is an alias of `internal_oracle`. Enrollment is a **named vouch**: the actor’s live key is why the child key exists (`vouched_by`). Python DuckDB and Go/Rust in-memory keys carry the same `vouched_by` / `may_enroll` / `may_commands`. The published command matrix is the ceiling; `may_commands` is an optional subset (front desk may `RegisterVoter` while the ballot builder may not). `may_enroll` is which roles this key may vouch for; scope only shrinks. Party may enroll `observer` / `precinct` when the Director granted that. Revoke does not cascade. Government may map a card onto another seat. `precinct_scope` is `*` (troubleshooter, any precinct) or a comma list. Out-of-scope writes are `403`; they are not applied and then hunted. `CompensateCommand` is the append-only undo when a `*` key or a mistake still wrote. There is no clerk password table. Passkeys are not the enrollment path. Matrix: [15-endorsement.md](15-endorsement.md).
- **Revoke is the password change.** `RevokeHardwareKey` immediately sets that `key_id` `valid=false` (attribution required). The ledger list is what ZTE honors; a federal CRL is extra. Stolen card: seconds. Last remaining key for a seat is still revoked (`last_key_for_seat`); that is a freeze-shaped event, public, not a silent SQL update. There is no hard-delete of keys. `GET /queries/HardwareKey?id=` and `ListHardwareKeys` are official-only.
- **Revoked-key cache.** Command auth checks membership in a small in-process set of revoked `key_id`s. Miss is **No** (not revoked). TTL rebuilds from the ledger (`ZTE_REVOKE_CACHE_TTL_SECONDS`, start **5**). The node that applied revoke also `remember()`s immediately so it does not wait the TTL. Other processes wait until refresh. Not a bloom filter; enrolled writers stay hostname-shaped.

## Placeholder: platform passkeys (phone keys sites push)

**Stub implemented with disclaimers. Signatures are NOT verified.** Officials still pick a seat id in `/official`. Do not ship this as voter login. Do not treat a successful bind as PIV enrollment.

What sites are pushing in 2026 is **passkeys**: discoverable WebAuthn credentials held by the platform credential manager (iCloud Keychain, Google Password Manager / Android Credential Manager, Windows Hello). The private key stays on the device (or synced vault). The site stores a public key. Unlock is the phone/laptop screen lock (Face ID, fingerprint, PIN).

| Surface | API (research, not code) |
| --- | --- |
| Web | [WebAuthn Level 3](https://www.w3.org/TR/webauthn-3/) `navigator.credentials.create` / `get`. **Conditional UI** (`mediation: "conditional"`, `autocomplete="username webauthn"`) is the autofill prompt. Guide: [passkeys.dev](https://passkeys.dev/). |
| iOS / macOS | [AuthenticationServices](https://developer.apple.com/documentation/authenticationservices/supporting-passkeys) `ASAuthorizationPlatformPublicKeyCredentialProvider`. Associated Domains `webcredentials:`. |
| Android 9+ | [Credential Manager](https://developer.android.com/identity/passkeys) `CreatePublicKeyCredentialRequest` / `GetCredentialRequest`. Digital Asset Links. |
| Cross-device | Phone as roaming authenticator (“passkey from another device” / FIDO Cross-Device Authentication). |

**Not this:** the W3C [Digital Credentials API](https://www.w3.org/TR/digital-credentials/) (mDL / presentations). That is a different chooser. Do not mix it with WebAuthn passkeys.

**ZTE mapping in this stub:** `BeginPasskeyChallenge` / `FinishPasskeyRegister` / `FinishPasskeyUnlock` bind a WebAuthn `credential_id` to an already enrolled seat. The server matches `clientDataJSON.challenge` only. It does **not** verify `authenticatorData` or the assertion signature (`signature_verified: false` on every response). Enrollment of a real writer remains 3-of-5 PIV. Ledger still stores `actor_key_id`. Synced cloud vaults are a different threat model than a FIPS token.

Every JSON body and the `/official` banner repeat PLACEHOLDER disclaimers. Ordinary personal view is unchanged (ACK only).

## What this is not

- Not "Fabric requires YubiKey." `LedgerDriver` takes an enrolled `actor_key_id`. Fabric maps that to an MSP identity if the adapter is Fabric; DuckDB fake maps it to a row.
- Not a voter login method. Ordinary personal view is not official signing.
- Not a canary meter. Precinct envelopes are physical. See [23-canary-oracle.md](23-canary-oracle.md).

## Sources

- NIST FIPS 201-3, *Personal Identity Verification (PIV)*: [DOI](https://doi.org/10.6028/NIST.FIPS.201-3), [PDF](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.201-3.pdf).
- NIST SP 800-73-5, *Interfaces for Personal Identity Verification*: [DOI](https://doi.org/10.6028/NIST.SP.800-73pt1-5).
- Homeland Security Presidential Directive 12 (Aug. 27, 2004): [DHS](https://www.dhs.gov/homeland-security-presidential-directive-12).
- W3C Web Authentication Level 3: <https://www.w3.org/TR/webauthn-3/> (Level 2 still: <https://www.w3.org/TR/webauthn-2/>).
- Passkeys (RP guide): <https://passkeys.dev/>; Android: <https://developer.android.com/identity/passkeys>; Apple: <https://developer.apple.com/documentation/authenticationservices/supporting-passkeys>.
- Catalog: [REFERENCES.md](../sources/REFERENCES.md).
