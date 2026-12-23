# Source: election-infrastructure gist

The public gist is the **portable design baseline**. In theory anyone can implement the system from it. This repo's session stack (DuckDB, Redis, YAML-on-disk, Swift/Kotlin, gRPC binding, Fabric version pin) is **implementation detail**, not a gist requirement. The public jobs/paper offer and **Crypto Fairy** metaphor live at [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me).

**Current gist:** DESIGN BASELINE **2026-12-23 #18**. Snapshot: [election-infrastructure-gist-raw.md](election-infrastructure-gist-raw.md). Page: https://gist.github.com/twinforces/d99236e3da06118ee14506f6979997e5

Standards and statutes named in the gist (FIPS 201, HAVA, VRA §208, VVSG, SHA-256) are footnoted in [REFERENCES.md](REFERENCES.md). The snapshot body is not rewritten.

Architecture notes in this repo still win on contracts (OpenAPI, JSON Schema) and on stack choices. If gist and notes disagree on **rules**, fix the gist.

## In the gist as of #18 (moved from session notes)

- Mark fill start 10%. Vote-for-1 most-filled box. Tie epsilon is **half the fill threshold**.
- Emoji sequences **only when names in a contest are similar**. Distinct names print as names. Small distinctive allow-list (not frown vs smile). Fake Dan Sullivan is a designer reject and socially expensive. Off-list is a designer reject. Scan warp and occupancy use ovals, not glyphs.

- Known red-team attacks already run. Similar-name contests without unique sequences: designer reject. Lookalike shirts and sole-office custody are IRL. Want unit tests on DETECTED / patched rows and designer similar-name reject.

- Writers: [FIPS 201-3](https://doi.org/10.6028/NIST.FIPS.201-3) PIV / NSA-evaluated hardware (not Fabric MSP as the product).
- **1 person = 1 successful vote.** Voids, spoils, walk-aways, held provisionals are logs. EAC sheet inventory stays. Public count is people, not a scanner tape. Scan ≠ count.
- Physical hopper: hands or a **6–12 bin collator** (random k in 2..n into all n bins). Dual-scan may be **one camera, two passes**, pair by `U`.
- Vendor qualification floor: 300 dpi, 2 px fiducials, 1 px boxes, 1-pixel stretch grid + glyph test.
- Freeze cutoff is legislative (7-day possible vs time to notice a roll hack); [HAVA provisionals](https://www.law.cornell.edu/uscode/text/52/21082).
- First- and last-name frequencies on the bulletin board and in client apps (loose ethnicity / sex proxies; counts only).
- Live **dual-scan on vote boxes** (mark / no-mark per selection region), not pixels.
- **Canary two-part id:** always on. Slip is one QR (`C` = envelope secret `E`). Claim stores `SHA-256(C || U)`, not `U`. Reveal `C` and `U` after image commit. Ordinary voters: ACK only.
- Canaries: walk-up, hourly physical envelope, scanners never read `C`, page-id **after** image commit. Paper wins spoiler speech.
- **Mulligan:** detection is published; re-run is a government decision; bad actors still pay if they decline the re-run.

## Session-only (not required to implement from the gist)

NIST CDF JSON profiles, CQRS REST+JSON (gRPC optional), DuckDB, Redis Streams, pretty flow YAML, UUIDv7 class pointers, native iOS/Android, MIT, Docker Compose, OpenSearch, the C++/Go/Rust first counter copies, virtual shufflers at count.
