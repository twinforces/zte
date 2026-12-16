# 11 — Clients (M-V-VM)

## Why

When we reach coding, Model-View-ViewModel keeps election rules out of widgets. Unit-test Model and ViewModel heavily. The View is thin: React + Tailwind on web; **native Swift on iOS and Kotlin on Android**; official/auditor console as another View on the same CQRS contracts. No React Native. No Flutter. Details: [17-languages.md](17-languages.md).

## Models

Facts: VRI records as shown to the voter, ERR aggregates, **last-name and first-name frequencies**, image commitment status, ACKs, EEL-derived notifications. Models do not call Fabric or OpenSearch; they consume CQRS query DTOs. Frequency tables are public counts, not PII.

## ViewModels

Choose what is on screen (which election, which ACK, which disagreement banner). Never hold scanner PNGs of ordinary ballots in the voter app. Ordinary personal view is **you voted, we got it**. Contest-level or page-id detail is **canary-only**.

## Optional checksum (two-part ballot id)

**Government optional. Default off.** Envelope canaries and ACK-only ordinary view do not depend on it. When **on**, canaries and ids **balance**: you can confirm how a sheet was **counted** only if you can form the checksum key. That key is **two parts**. Detail: [22-identity.md](22-identity.md).

- **`U`:** unique id on the **paper** (registration marks). Scanners need it. A booth photo can capture it.
- **`E`:** secret on the **envelope slip**. Only canaries get a slip. Ordinary voters never see `E`.
- **`checksum_id = SHA-256(E || U)`.** Plug that into the public canary page / checksum. That is how you confirm the digital `WireBallot` for that sheet.

A photo of the marked paper is still paper (you marked X). It is not a proof of inclusion in the published set, because the lookup key needs `E`. A stolen slip without the matching paper is equally useless.

Ordinary personal view: ACK only. Do not put `E`, `U`, or `checksum_id` in `PersonalStatus`. Do not use voter-record id as a checksum input. No audio souvenir for non-canaries.

Canary app (after commit + reveal): canary types or scans `E` from the slip and `U` from the paper (or the reveal payload includes both under their control) and fetches `checksum_id`.

## Views

- Smartphone: fully native iOS (Swift) and Android. Shared contracts and Python ViewModel test vectors, not a shared UI toolkit. **Not the current demo.**
- Web (React + Tailwind): `/public` shows aggregates and both name-frequency tables.
- Official/auditor console (PIV gated). Auditors can fetch original marked images plus canonical substitutions; voters cannot. Contest admin on `/official` is a **government clerk** task and shows the resulting ballot section (`GET /preview/ballot.png` with `precinct_id`) next to `DefineContest` / `DefineOption` / `AssignStyleContest` / `PublishBallotDefinition`.

Web ACK + public board: [clients/web](../../clients/web/README.md). Official registration console: `/official` (PIV stand-in = enrolled `actor_key_id`). Python ViewModel vectors: `services/personal-view/viewmodel.py`. **Demo is web-only for now.** Native Swift/Kotlin remain the product lock for phones; they are not this demo. API HTML is generated from the OpenAPI YAML on every CI run. Screenshot gallery: [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/) ([docs/demo/](../demo/)).
