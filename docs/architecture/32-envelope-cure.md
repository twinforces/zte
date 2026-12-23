# 32 — Envelope signature review and cure

## Official process (not invented here)

Mail identity is the **return envelope**, not the ovals. Oregon’s Vote by Mail Procedures Manual (rev. 03/2024, OAR 165-007-0030) and [ORS 254.431](https://www.oregonlegislature.gov/bills_laws/ors/ors254.html):

- Compare the envelope signature to the voter’s registration record (OCVR).
- **Obvious match:** one county elections official may accept (manual: a signature with obvious and predominantly matching characteristics).
- **Distinctive dissimilarity or unsigned:** at least **two different** county elections officials before accept or reject.
- Signature staff are the people authorized to count ballots ([ORS 254.476](https://www.oregonlegislature.gov/bills_laws/ors/ors254.html)). Relatives of a candidate do not verify.
- After a remaining challenge, the voter has **21 calendar days after the election** to provide evidence. Failure can inactivate the registration (Yamhill observer guide).

Lane County: sorter ASV → green / yellow / red trays; yellow gets **Tier 1** (most recent specimen) then **Tier 2** (all specimens, elevated credentials). Party affiliation is not a factor in the *geometry* of the signatures. Yamhill’s second look is a **bi-partisan team**. SOS integrity pages: authorized staff work in **bipartisan teams** when opening envelopes.

NCSL: most states that verify mail ballots use signature comparison, often bipartisan teams; 35 states plus DC have a statutory cure. Deadlines differ (Oregon 21 days; Colorado 8; Washington 21).

This is **not** NVRA registration, and not a party veto of who may register. Parties sit on the second look and may observe. They do not `RegisterVoter`.

## ZTE mapping

`ZTE.CurePolicy` in [command-matrix.json](../contracts/command-matrix.json): `mismatch_reviewers` 2, `distinct_keys`, `distinct_parties`, `cure_days_after_election` 21. Versioned data, not a slogan.

Commands (capture, envelope still sealed):

| Command | When |
|---|---|
| `RecordMailReceived` | Envelope arrived. Status `received`. Not a count. |
| `RecordSignatureReview` | T1/T2 `match` / `mismatch` / `unsigned`. Body `party_id` is the reviewer’s affiliation. |
| `ChallengeMailEnvelope` | Optional explicit challenge. T2 mismatch also sets `challenged`. |
| `RecordCureNotice` | Challenge letter went out. |
| `RecordCureReceived` | Voter returned the cure. |
| `AcceptMailEnvelope` | Clerk accepts the cure evidence. |
| `RecordMailCounted` | Only after status `accepted`. Occupancy is still later, after deconstruct. |

Query `MailEnvelopeQueue`. Clerk glass `/official/cure`. Envelope and OCVR images on that desk are **PLACEHOLDER** labels. Do not OCR handwriting.

Ballot review on the same desk: `BallotReviewQueue` shows the sheet **right-way-up** (`oriented_png_sha256` from `canonicalize_png`). Oval **fills** ride on the review; a fill-threshold slider re-picks mark/no-mark on the hand-marked light ticks. Each person posts `RecordBallotInterpretation`. `RecordVoterContact` logs that staff reached the voter. Signature cure still uses `RecordCureNotice`.

Write-in cure: occupied oval crop, humans **type** the name (`RecordWriteInCure`). Autocomplete is previously typed names (`WriteInNameHints`). Not OCR.

Python capture prototype enforces the gate. Native Go/Rust mail count does not yet.

## Uncountable is counter-commit failure

Scanners always persist images. Dual-scan mismatch is `ZTE.ScanDisagreement` (cameras disagree; occupancy still belongs to counters). It is **not** `ZTE.UncountableSheet`. Uncountable is when the occupancy triple cannot commit (`reason=counter_disagreement`, counting `UncountableSheets`) or when a clerk labels torn / damaged / blank stock. Precinct close `sheets.uncountable` is that inventory. Overvote *ovals* still occupy bits. VVSG 1.1.9 accepted/rejected reviewed is that report, without trusting a tabulator tape.

## What we did not copy

ASV software scores are not a ZTE oracle. T1/T2 are human facts. Opening the envelope stays bipartisan and **after** accept; that deconstruct desk is not this slice.
