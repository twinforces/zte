# 11 — Clients (M-V-VM)

## Why

When we reach coding, Model-View-ViewModel keeps election rules out of widgets. Unit-test Model and ViewModel heavily. The View is thin (React + Tailwind on web; React Native or Flutter on mobile; official/auditor console as a third View on the same ViewModels where possible).

## Models

Facts: VRI records as shown to the voter, ERR aggregates, image commitment status, ACKs, EEL-derived notifications. Models do not call Fabric or OpenSearch; they consume CQRS query DTOs.

## ViewModels

Choose what is on screen (which election, which ACK, which disagreement banner). Never hold scanner PNGs of ordinary ballots in the voter app.

## Views

- Smartphone (iOS/Android), shared codebase.
- Web.
- Official/auditor console (hardware-key gated commands).

No implementation in this pass.
