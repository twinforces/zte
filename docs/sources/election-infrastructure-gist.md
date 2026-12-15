# Source: election-infrastructure gist

ZTE did not start from the 2026-12-15 Grok session prompt. That prompt distilled a **prior public baseline**: a GitHub gist used as a red-team analyst prompt against a continuous-audit, zero-trust election design.

Registration work waits until this gist and the architecture notes **agree**. Where they still differ, this file says which way we are moving.

## Locator

| Field | Value |
|---|---|
| Public gist | https://gist.github.com/twinforces/d99236e3da06118ee14506f6979997e5 |
| Raw | https://gist.githubusercontent.com/twinforces/d99236e3da06118ee14506f6979997e5/raw |
| Gist filename | `Elections.md` |
| Baseline line | bump toward `DESIGN BASELINE (version 2026-12-15 #8)` when the public gist is edited |
| Snapshot in this repo | [election-infrastructure-gist-raw.md](election-infrastructure-gist-raw.md) |
| Session prompt that omitted this | [ORIGIN-PROMPT.md](../ORIGIN-PROMPT.md) |

The gist is a **red-team operating prompt** wrapped around a **design baseline**. ZTE implements the baseline (as reconciled), not the card-image generator.

## Into the gist (architecture already wants this)

**First-name frequencies** on the public bulletin board **and in client apps**, beside last-name frequencies.

- Last name is a very loose proxy for ethnicity.
- First name is a loose proxy for sex.
- Together they are a continuous audit of the roll for patterned add/drop, not a demographic census and not a claim that a name determines identity. Counts only; no voter ids.

Edit the public gist registration/public-channel bullets to say both distributions. Until GitHub catches up, treat architecture notes as the desired gist text.

## Architecture moving toward the gist

**Canaries:** walk-up at the precinct; staff meter. Physical **hourly envelope** of slips. Spoiler canaries (speech ≠ paper) are resolved by paper. Page-id still **after** image commit so scanners stay blind (gist improvement, not a contradiction of staff metering). [23-canary-oracle.md](../architecture/23-canary-oracle.md).

**Official identity:** gist writers are known MSP/CA identities. Architecture: **FIPS 201 PIV**. A YubiKey only unlocks the private key (PIN/biometric). Fabric MSP is the same idea on the adapter. [25-auth-piv.md](../architecture/25-auth-piv.md).

## Still split on purpose

| Topic | Gist #7 | Reconciled lock | Note |
|---|---|---|---|
| Live dual-scan | Pixel tolerance after alignment | **Vote boxes** (`ZTE.WireBallot`) | [19](../architecture/19-wire-ballot.md) |
| Scanner qualification | (same as live) | Marks + B/W thresholds; pixel grid **stretch**; pixels missed `f`→`fl` | [19](../architecture/19-wire-ballot.md) |
| Ordinary receipt | Optional checksum / audio archive | ACK only; optional **canary** checksum `E`+`U` (default off) | [11](../architecture/11-clients-mvvm.md), [27](../architecture/27-government-decisions.md) |
| Counters | Unspecified languages | Many implementations; first copies C++/Go/Rust | [17](../architecture/17-languages.md) |
| Personal cohort widgets | Optional same lastname/party in the app | Public first+last frequencies on BB **and** clients; ordinary app still ACK for *marks* | [11](../architecture/11-clients-mvvm.md) |

NIST JSON, DuckDB, Redis, YAML, native Swift/Kotlin, MIT are session additions. They are not gist contradictions. See [CHOICES.md](../architecture/CHOICES.md).
