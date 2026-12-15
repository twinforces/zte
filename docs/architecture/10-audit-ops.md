# 10 — Audit and operations

## Why

RLA, observers, and mulligan are the human half of zero-trust. Software must make the honest path easy and the dishonest path loud.

## Dashboard

Aggregates (ERR), reconciliation (committed images vs paper batches vs roll turnout), canary hit rates, provisional rates, lastname frequencies. Backed by OpenSearch queries, not by trusting a single counter process.

## RLA

Sampler/expander over committed image ids (ballot comparison against paper). **Risk limit `alpha` is a governance knob**, not an architecture constant. Stratification lists too. See [21-governance-knobs.md](21-governance-knobs.md). Expansion is a command with an audit trail (EEL + ledger). Auditors also compare original marked PNG vs canonical substitution vs paper. Public cannot fetch originals.

## Early public commitment

Hashes of image batches and ballot definitions publish as soon as they exist, so a later rewrite is visible.

## Mulligan

`ZTE.MulliganTrigger` from disagreement, failed canaries, dual-scan systematic mismatch, or accepted observer reports. Policy attaches a double-cost fine; the software records the trigger and freezes further ordinary counting commands until a new election event id.

## Observer/captain intake

Dual-party reports. Stored, listed on the bulletin board at a non-identifying summary grain, full text permissioned.
