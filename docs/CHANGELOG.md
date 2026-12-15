# CHANGELOG

Long-term history. What / Why / How + git hash.

## 2026-12-15 — Architect skeleton

**What:** Created public GitHub repository `twinforces/zte`. Landed architecture notes, NIST CDF JSON snapshots, ZTE extension schema, CQRS OpenAPI stub, driver Why-notes, sequence diagrams, and empty service/client placeholders.

**Why:** Zero-trust election design must be reviewable before any counter, scanner, or ledger code exists. Paper remains ground truth; types start from NIST so later interchange is not a translation project.

**How:** `git init` inside `~/Development/zte` only. `gh repo create zte --public`. Vendored VRI, ERR v2, CVR, EEL, and Ballot Definition JSON at pinned SHAs. Did not vendor XML onto the wire.

**Hash:** `284f745951bf785dc91e0f533f39eac3a1ef79eb`
