# CHANGELOG

Long-term history. What / Why / How + git hash.

## 2026-12-15 — Canonical design choices

**What:** Added `docs/architecture/CHOICES.md`: locked picks with why, refused alternatives, and pointers. README reader step 1.

**Why:** A canonical list so later implementers do not re-litigate DuckDB, Redis, YAML forests, native mobile, or 3-of-5.

**How:** Index only; numbered notes remain the detailed spec. ORIGIN-PROMPT stays historical.

**Hash:** `f83ce581798d15039ebde66b677de101808d027f`

## 2026-12-15 — DuckDB not Postgres

**What:** Local non-ledger store is DuckDB (embedded file). Removed Postgres from Compose.

**Why:** Ledger holds permissioned truth. Postgres was a second always-on database we do not need.

**How:** [docs/architecture/24-local-store.md](architecture/24-local-store.md).

**Hash:** `037f4c658d4e771b40053978a266e0881d0712fb`

## 2026-12-15 — ORIGIN-PROMPT historical intent

**What:** Added `docs/ORIGIN-PROMPT.md` (verbatim first prompt, later overrides table, session decisions without their own notes).

**Why:** The spec lives in architecture notes; the prompt still explains why the pass started.

**How:** README reader step 7. Not a second spec.

**Hash:** `131972d97c9a3e680c1fb087566a9f05666b8b3b`

## 2026-12-15 — Canary coupons and Patriots

**What:** Public ledger canary coupons. Real parties redeem with one hardware key. Unaffiliated volunteers are virtual party **Patriots** (`party_id=patriots`), auto-redeemed in chaincode on check-in after prior intent. No NGO. Page-id after image commit.

**Why:** Office-issued canaries are self-graded. Party bless was an unnecessary gate for citizens. Auto-sign is a chaincode rule, not a drawer key.

**How:** [docs/architecture/23-canary-oracle.md](architecture/23-canary-oracle.md), coupon types, sequence 03.

**Hash:** `63dc0fb17c9b8ca449fbcfa1d9fbcc44e92f375c`

## 2026-12-15 — Decision lock-in

**What:** 3-of-5 endorsement with withholding-as-attack; native Swift/Kotlin; counters C++/Go/Rust; SHA-256 of file bytes; canonical public ballots with substitution; stray marks forbidden outside selection regions; canary 1*party*hour per precinct; MIT; Redis Streams; Mark/No-Mark `ZTE.WireBallot`; Fabric as first ledger because it exists; YAML forests with class tags; ordinary personal-view ACK only.

**Why:** Close Architect questions that would otherwise leak into the first Implementer slice. Hard-delete remains a bug, not a GDPR button.

**How:** docs/architecture/15–22 plus `ZTE.WireBallot`, `ZTE.ElectionKnobs`, `ZTE.UuidV7`. Pretty flow-style YAML on disk; compact JSON on the wire.

**Hash:** `af958d842892662f6410a1588f01662a1a0f8b83`

## 2026-12-15 — Architect skeleton

**What:** Created public GitHub repository `twinforces/zte`. Landed architecture notes, NIST CDF JSON snapshots, ZTE extension schema, CQRS OpenAPI stub, driver Why-notes, sequence diagrams, and empty service/client placeholders.

**Why:** Zero-trust election design must be reviewable before any counter, scanner, or ledger code exists. Paper remains ground truth; types start from NIST so later interchange is not a translation project.

**How:** `git init` inside `~/Development/zte` only. `gh repo create zte --public`. Vendored VRI, ERR v2, CVR, EEL, and Ballot Definition JSON at pinned SHAs. Did not vendor XML onto the wire.

**Hash:** `284f745951bf785dc91e0f533f39eac3a1ef79eb`
