# 23 — Canaries (precinct envelope)

## Why

A canary is a scarce, **willingly linkable** sheet so the public can notice missing or swapped ballots. The office must not print an unlimited stack or publish the day's list before the shutter. There is **no canary NGO**. Chaincode coupons and a Patriots virtual party were a software rate limiter. The gist already had the simpler thing: people say "I am a canary" at the precinct, and **staff meter** the rate.

The meter can be **physical**: each precinct has an **envelope of canary slips allowed this hour**. When the envelope is empty, that hour is done. Observers from both parties watch the envelope the same way they watch ballot stock. Software records that a slip was used. It does not invent extra slips.

## How it works

1. Voter (or party worker) asks at check-in: I am a canary.
2. Staff take one slip from this hour's envelope (or refuse if empty). Dual-control / observers. If government enabled the optional checksum, the slip carries envelope secret **`E`** and the paper has unique **`U`**; lookup needs both. If checksum is off, the slip is only a meter.
3. Ledger records a **claim** (precinct, hour, slip id), not a public page-id yet. Scanners stay blind.
4. Ordinary shuffle, dual-scan, image commit.
5. **Then** reveal: public canary page (image, `WireBallot`). If checksum is on, the page is keyed by `checksum_id = SHA-256(E || U)`. Early reveal is an EEL event. See [22-identity.md](22-identity.md).

Starting envelope size can still be `1 * party * hour` of slips if governance wants that density. The number is how many slips they stuffed, not a mint transaction the office can quietly retry. Unused slips **do not** carry to the next hour (no morning dump of the afternoon inventory).

Walk-up is allowed. Prior intent is optional, not required. Coercion risk exists; the envelope plus observers and the public count of claims are the detection, not a software ban on asking.

## Spoiler canaries

A canary may say how they will vote (or publish an expected `WireBallot`) and then mark the paper differently. **Paper is ground truth.** The published image and the paper match each other; they need not match the speech. That gap is not a silent steal of someone else's ballot. It is a spoiled or dishonest canary. Call it DETECTED for that sheet if you were using their speech as an oracle; do not mulligan the precinct on speech-vs-paper alone.

Identified **test ballots** (external oracles, commit/reveal) stay a separate path. Do not mix them with canaries.

## What this replaces

3-of-5 **minted coupons**, party hardware-key redeem, and Patriots chaincode auto-sign are **not** the table stake. They may return later as an overlay on the same envelope. Until then, do not require a YubiKey in a drawer labeled Patriots, and do not require gov co-sign to hand out a slip.

Office-printed "here is your canary, we picked you" remains forbidden. The voter asks; the envelope limits.

## Public vs permissioned

**Public:** claims used vs remaining this hour, precinct, hour, post-reveal page-id and canary images.

**Not public before reveal:** legal name, raw page-id. After reveal the sheet is linkable; the civil name need not hit the billboard.
