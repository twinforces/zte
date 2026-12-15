# RECENTGOALS

## Canonical choices list (active)

**What:** One Why-first index of intentional design picks (DuckDB, languages, Redis, YAML, Fabric, NIST, endorsement, canaries, knobs, …).

**Why:** Posterity should not hunt 24 notes or the original prompt to learn what we refused (Postgres, NATS, RN/Flutter, XML-on-REST).

**How:** [architecture/CHOICES.md](architecture/CHOICES.md). Linked from README, 00, 14, ORIGIN-PROMPT.

**Hash:** `f83ce581798d15039ebde66b677de101808d027f`

## DuckDB local store (active)

**What:** Replace Postgres with DuckDB for local non-ledger working sets.

**Why:** Important facts are already on Fabric. A county-wide SQL server is overkill and extra ops.

**How:** [architecture/24-local-store.md](architecture/24-local-store.md). Compose no longer runs Postgres.

**Hash:** `037f4c658d4e771b40053978a266e0881d0712fb`

## ORIGIN-PROMPT (active)

**What:** Historical copy of the session-start Grok prompt plus a log of decisions that never got numbered architecture notes.

**Why:** Distilled invariants are easier to implement against; the original intent still needs a home so later-us does not "fix" RN/Flutter back in.

**How:** [ORIGIN-PROMPT.md](ORIGIN-PROMPT.md). Architecture notes remain the spec.

**Hash:** `131972d97c9a3e680c1fb087566a9f05666b8b3b`

## Canary coupons (active)

**What:** Party coupons (one key) plus Patriots virtual party (chaincode auto-sign). Intent ahead, check-in day-of.

**Why:** Citizens should not need a party bless. Auto-sign is a rule, not a hidden key.

**How:** [23-canary-oracle.md](architecture/23-canary-oracle.md).

**Hash:** `63dc0fb17c9b8ca449fbcfa1d9fbcc44e92f375c`

## Architect decisions lock-in (active)

**What:** Redis Streams; wire ballot; Fabric-as-first-impl; ACK-only personal view; Kotlin; pretty flow-style YAML on disk; UUIDv7 PKs (class+UUID pointer); governance knobs.

**Why:** Numbers that are political or empirical must not hide in code. YAML aliases are pointers, not an expansion bomb.

**How:** Notes 19–21, `ZTE.ElectionKnobs`.

**Hash:** `af958d842892662f6410a1588f01662a1a0f8b83`

## Architect skeleton (done)

**What:** Public `twinforces/zte` with NIST CDF-based contracts and sequences. No application implementation.

**Hash:** `284f745951bf785dc91e0f533f39eac3a1ef79eb`
