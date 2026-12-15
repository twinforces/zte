# 11 — Clients (M-V-VM)

## Why

When we reach coding, Model-View-ViewModel keeps election rules out of widgets. Unit-test Model and ViewModel heavily. The View is thin: React + Tailwind on web; **native Swift on iOS and Kotlin on Android**; official/auditor console as another View on the same CQRS contracts. No React Native. No Flutter. Details: [17-languages.md](17-languages.md).

## Models

Facts: VRI records as shown to the voter, ERR aggregates, image commitment status, ACKs, EEL-derived notifications. Models do not call Fabric or OpenSearch; they consume CQRS query DTOs.

## ViewModels

Choose what is on screen (which election, which ACK, which disagreement banner). Never hold scanner PNGs of ordinary ballots in the voter app. Ordinary personal view is **you voted, we got it**. Contest-level or page-id detail is **canary-only**.

## Views

- Smartphone: fully native iOS (Swift) and Android. Shared contracts and Python ViewModel test vectors, not a shared UI toolkit.
- Web (React + Tailwind).
- Official/auditor console (hardware-key gated). Auditors can fetch original marked images plus canonical substitutions; voters cannot.

No implementation in this pass.
