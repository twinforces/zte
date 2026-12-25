# 23 — Canaries (precinct envelope)

## Why

Stage map: [33](33-stages.md). Sequence: [03-canary-issuance.mmd](../sequences/03-canary-issuance.mmd). Identified test-ballot path (retired): [04-test-ballot-inject.mmd](../sequences/04-test-ballot-inject.mmd).

A canary is a scarce, **willingly linkable** sheet so the public can notice missing or swapped ballots. The office must not print an unlimited stack or publish the day's list before the shutter. There is **no canary NGO**. Chaincode coupons and a Patriots virtual party were a software rate limiter. The gist already had the simpler thing: people say "I am a canary" at the precinct, and **staff meter** the rate.

The meter can be **physical**: each precinct has an **envelope of canary slips allowed this hour**. When the envelope is empty, that hour is done. Observers from both parties watch the envelope the same way they watch ballot stock. Software records that a slip was used. It does not invent extra slips.

## How it works

1. Voter (or party worker) asks at check-in: I am a canary.
2. Staff take one slip from this hour's envelope (or refuse if empty). Dual-control / observers. The slip is **one QR**. Payload is coupon **`C`** (high-entropy, not a UUIDv7 timestamp). It is not on the ballot. Scanners never read `C`. This `C` is the envelope secret **`E`** in [22-identity.md](22-identity.md).
3. Bind at the counter, not a sticky note: scan slip QR and ballot QR, ledger stores **`bind = SHA-256(C || U)`** (domain-separated), precinct, hour, slip id. It does **not** store `U`. `C` cannot later unlock a different sheet. The check-in device must not persist `U` after the hash (a pad that logs the ballot QR is the shopping-list attack).
4. Ordinary shuffle, dual-scan, image commit. Nothing in-band tells a camera this sheet is a canary.
5. **Then** reveal, at leisure: submit `C` and `U`. Hash must match the claim; `C` is single-use; that `U` must already have an image commitment. Public canary page (image, `WireBallot`) is keyed by `checksum_id = SHA-256(C || U)`. Early submit is an EEL event, no page. See [22-identity.md](22-identity.md).

Slice: registration commands `LoadCanaryEnvelope`, `RecordCanaryClaim`, `RevealCanary`. Capture `CommitImagePair` / `PairScanPasses` post `NoteImageCommitment` for that `U` (injectable in tests; live `ZTE_REG`). Lab `NoteImageCommitment` remains for registration-only fixtures. A down registration does not unwind the camera pair.

Walk-up already tells staff **that this person asked**. That leak is the room, not the ledger. The bind hash is so the office does not get a list of canary `U`s to pull from the box. After reveal the **sheet** is linkable on purpose; the civil name still need not hit the billboard.

Starting envelope size can still be `1 * party * hour` of slips if governance wants that density. The number is how many slips they stuffed, not a mint transaction the office can quietly retry. Unused slips **do not** carry to the next hour (no morning dump of the afternoon inventory).

Walk-up is allowed. Prior intent is optional, not required. Coercion risk exists; the envelope plus observers and the public count of claims are the detection, not a software ban on asking.

## Spoiler canaries

A canary may say how they will vote (or publish an expected `WireBallot`) and then mark the paper differently. **Paper is ground truth.** The published image and the paper match each other; they need not match the speech. That gap is not a silent steal of someone else's ballot. It is a spoiled or dishonest canary. Call it DETECTED for that sheet if you were using their speech as an oracle; do not mulligan the precinct on speech-vs-paper alone.

Identified **test ballots** (`CommitTestBallot` / `RevealTestBallot`) are **retired**. They were a substitute canary for lab scan+count. Kitchen fixtures and poison packs still mix paper; they are not a second public linkable path.

## What this replaces

3-of-5 **minted coupons**, party hardware-key redeem, and Patriots chaincode auto-sign are **not** the table stake. They may return later as an overlay on the same envelope. Until then, do not require a YubiKey in a drawer labeled Patriots, and do not require gov co-sign to hand out a slip.

Office-printed "here is your canary, we picked you" remains forbidden. The voter asks; the envelope limits.

## Public vs permissioned

**Public:** claims used vs remaining this hour, precinct, hour, post-reveal canary page keyed by `checksum_id`.

**Not public before reveal:** legal name, `U`, `C`. After reveal the sheet is linkable; the civil name need not hit the billboard. The permissioned claim is the bind hash, not the bare `U`.
