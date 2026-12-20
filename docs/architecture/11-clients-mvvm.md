# 11 — Clients (M-V-VM)

## Why

When we reach coding, Model-View-ViewModel keeps election rules out of widgets. Unit-test Model and ViewModel heavily. The View is thin: React + Tailwind on web; **native Swift on iOS and Kotlin on Android**; official/auditor console as another View on the same CQRS contracts. No React Native. No Flutter. Details: [17-languages.md](17-languages.md).

## Models

Facts: VRI records as shown to the voter, ERR aggregates, **last-name and first-name frequencies**, image commitment status, ACKs, EEL-derived notifications. Models do not call Fabric or OpenSearch; they consume CQRS query DTOs. Frequency tables are public counts, not PII.

Clerk React uses **[grumpy-react](https://github.com/twinforces/grumpy-react)**: **key-value coding** late-binds form fields to objects; **UIType** formats/validates/sorts because HTML is always a string (enums are pick-one); **TTL query cache** so the first widget to need precincts (or parties, contests) requests it (spinny) and Design/Create reuse it (Command POST flushes that cache; QueryGate does not subscribe); **`QueryGate`** wraps those widgets so the view tree is also a data dependency tree (duplicate needs on a desk are zero cost, so popups plug in without a parent list store); a **named request catalog** registers each list GET and to-one fields store that name; **TableHelper** builds a **DataTable** from a list of key paths, and a pencil column copies the row onto a form model (working copy, not a ledger Update). Client models use the **generation gap**: `scripts/gen_web_models.py` overwrites `generatedModels.js` (OpenAPI names and NIST enums); `clerkModels.js` holds labels, placeholders, subText, and info bubbles and is not regenerated. KvcField: required star, info toggle, help text, human errors after blur. RelationPopup writes catalog `@id` (and to-many id lists) from a searchable overlay; it is not a native select. Existence checks stay on the server. Host glue: `clients/web/src/kvc/` (clerk models only).

## ViewModels

Choose what is on screen (which election, which ACK, which disagreement banner). Never hold scanner PNGs of ordinary ballots in the voter app. Ordinary personal view is **you voted, we got it**. Contest-level or page-id detail is **canary-only**.

## Optional checksum (two-part ballot id)

Canaries and ids **balance**: you confirm how a sheet was **counted** only if you can form the checksum key. That key is **two parts**. Detail: [22-identity.md](22-identity.md).

- **`U`:** unique id on the **paper** (registration marks). Scanners need it. A booth photo can capture it.
- **`C`:** coupon on the **envelope slip**, one QR. Only canaries get a slip. Ordinary voters never see `C`. (`C` is `E`.)
- **`checksum_id = SHA-256(C || U)`.** Precinct claim stores that hash, not `U`. Plug it into the public canary page after commit. That is how you confirm the digital `WireBallot` for that sheet.

A photo of the marked paper is still paper (you marked X). It is not a proof of inclusion in the published set, because the lookup key needs `C`. A stolen slip without the matching paper is equally useless.

Ordinary personal view: ACK only. Do not put `C`, `U`, or `checksum_id` in `PersonalStatus`. Do not use voter-record id as a checksum input. No audio souvenir for non-canaries.

Canary app (after commit + reveal): canary scans `C` from the slip and `U` from the paper and fetches `checksum_id`. iOS canary glass: **Greetings Patriot, thank you for volunteering to vote in public. Here is your ballot**, the recorded sheet image, then occupancy. Not a civil name. Ordinary ACK stays contest-free. Never hold scanner PNGs of ordinary ballots.

## Views

- Smartphone: fully native iOS (Swift) and Android. Shared contracts and Python ViewModel test vectors, not a shared UI toolkit. iOS Simulator stills live in [clients/ios](../../clients/ios/); no App Store. Kotlin waits.
- Web (React + Tailwind): `/` shows aggregates and both name-frequency tables. Projected-user glass has no architecture lectures. Implementers append `?lab=1` for PLACEHOLDER walls, OpenAPI links, and pending-policy copy.
- Official/auditor console (PIV gated). Auditors can fetch original marked images plus canonical substitutions; voters cannot. Clerk desks: `/official` hub, `/official/register` (VRI person/address/ids/classifications/request/party/lat-long; precinct picker; find voter; one Propose correction that is remove-plus-add; no `UpdateVoter`), `/official/create` (ERR contest vote variation, votes allowed, district, party catalog, reporting units, extra contest kinds, options; queue then `SubmitElectionDefinition`), `/official/schema` (search / inspect / edit every catalog object; leaf Define* Commands; inspect-only election event log), `/official/ballotdesign` (Ballot Definition format edges/orientation/OMR, face, symbols, publish, issue), `/official/clerks` (hardware card → seat/role/email; revoke). Same `?lab=1` gate.

Web ACK + public board: [clients/web](../../clients/web/README.md). Official registration console: `/official` (PIV stand-in = enrolled `actor_key_id`). Python ViewModel vectors: `services/personal-view/viewmodel.py`. iOS Simulator stills (ACK, board, canary; same ViewModel copy, no App Store): [clients/ios](../../clients/ios/). API HTML is generated from the OpenAPI YAML on every CI run. Screenshot gallery: [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/) ([docs/demo/](../demo/)).
