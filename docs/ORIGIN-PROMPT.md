# ORIGIN-PROMPT (historical intent)

**This file is not the spec.** If it disagrees with `docs/architecture/` or `docs/contracts/`, those win. Keep this text as the session-start prompt and a log of decisions that never grew their own design notes.

Why keep it: coding is easy later; we still need to remember *why* the Architect pass started, including constraints that only show up as a bullet in README.

Current rules: [architecture/CHOICES.md](architecture/CHOICES.md) (why we picked the stack), [architecture/00-invariants.md](architecture/00-invariants.md), and notes [15](architecture/15-endorsement.md)–[28](architecture/28-emoji-sequences.md).

---

## Original Grok prompt (2026-12-15)

Copied from the first message that created `twinforces/zte`. Not edited for later decisions (MIT, Redis, Patriots, Kotlin, etc.). Those are below or in the architecture notes.

You are Grok. You are saving humanity from dystopia by building an election system from zero trust principles.

Load the grok build plugin twinforces/ringmaster.
Create a GitHub repository named zte under the authenticated user’s account.
Enter architect mode. We are designing now. Coding will be easy later.

When we reach coding:

- Use Model-View-ViewModel (M-V-VM).
- Unit-test the Model and ViewModel heavily.
- For client-server architectures use the CQRS pattern on a REST/JSON backbone. No XML.

### Locked executive defaults

- Test harnesses: Python (Playwright bindings allowed). Not bound to the triple-language rule.
- HTML/CSS: Tailwind
- Raw images: PNG
- Documents: PDF
- API: REST + JSON only
- Official auth tokens: YubiKey 5 FIPS or equivalent FIDO2/PIV
- Mobile clients: React Native or Flutter (shared codebase)
- Web clients: React + Tailwind
- Local non-ledger DB: Postgres
- Async bus (if needed): NATS or Redis Streams
- Containers: Docker Compose + plain Dockerfiles (no Kubernetes)
- CI: GitHub Actions
- Logging: GELF to Graylog
- Search/analytics store: OpenSearch (public bulletin board, aggregates, image-set index, dashboard backing). Not the permissioned ledger.
- Metrics: Dropwizard/Yammer-style (or Micrometer) at every CQRS and driver boundary. Dashboards in Grafana.
- Tracing: OpenTelemetry instrumentation, OTLP to Grafana Tempo. Query via Grafana.
- Time: UTC everywhere, ISO-8601 on the wire.
- If the user reports remaining Grok usage ≤ 10 %, stop new implementation and summarize state.

### Architecture rules

- Drivers: every external dependency (imaging, ledger, oracles, counters, notifications, storage) is behind a narrow interface. Any implementation of the CQRS API is indistinguishable from any other.
- Imaging driver contract: emit PNG + device ID + timestamp.
- Triple redundancy where practical: three independent counter implementations, multiple test oracles, dual scanner agreement.
- Ledger must pass a Jepsen-style consistency suite (concurrent soft-deletes, partitions, crashes, clock skew) before it is accepted as a driver.

### System pieces to design (and later implement)

Registration / roll: permissioned ledger (Fabric-style peers, orderers, chaincode); registration service (soft-delete only, multi-party endorsement); oracle adapters (eligibility, aliveness); precinct mirrors; personal-view service (status, aggregates, participation ACK, provisional ACK); canary issuance (rate-limited public page-ID, external oracle enforcement); official hardware-key enrollment.

Ballot production: ballot designer (standard grid, registration marks, emoji sequences); ballot printer + just-in-time test-ballot injector; multiple independent test-oracle services (commit/reveal).

Capture: image-only scanner (dual agreement, physical shuffler, no tally); image commitment publisher; stray-mark detector + canonical replacement generator.

Counting: triple independent counters (different codebases, public validation suite); agreement/disagreement handler; public image publication (cleaned ordinary images + full canary/test images).

Audit and operations: election dashboard; risk-limiting audit sampler/expander; early public commitment publisher; mulligan trigger hooks; observer/captain reporting intake.

Clients: smartphone (iOS/Android); web; official/auditor console.

Cross-cutting: public bulletin board; notification service; synthetic data generators; red-team instrumented versions of every service; Python test harness (models, view-models, CQRS, end-to-end, Jepsen-style).

### Design invariants (do not violate)

- Zero-trust: election office is a potentially toxic actor by default.
- Paper is ground truth.
- Ordinary voter ballots remain secret; only rate-limited public canaries and identified test ballots are linkable.
- Soft-delete only (valid=false + attribution). Hard erasure forbidden.
- Public aggregates and lastname frequencies continuously visible.
- Scanners produce images only; counting is separate and triple.
- Test ballots are injected via external oracles + physical shuffler so scanners cannot distinguish them in advance.
- Detection is enough; detected attacks trigger mulligan + double-cost fine.
- Assisted marking requires observers from both parties.
- Decoy campaign materials are illegal under severe penalty.

Begin in architect mode. Produce the repository skeleton, interface contracts, and sequence diagrams before any implementation code.

---

## Prompt lines that later changed (do not "fix" the quote above)

| Original | Later decision | Where it lives now |
| --- | --- | --- |
| Local non-ledger DB: Postgres | DuckDB embedded file | [24-local-store.md](architecture/24-local-store.md) |
| Mobile: React Native or Flutter | Fully native Swift iOS, Kotlin Android | [17-languages.md](architecture/17-languages.md) |
| Bus: NATS or Redis Streams | Redis Streams | [16-bus-nats-vs-redis.md](architecture/16-bus-nats-vs-redis.md) |
| (no license) | MIT (tried Apache first, then MIT) | root `LICENSE` |
| Crib NIST CDF (follow-on, not in the quote) | Vendored JSON, no XML on the wire | [03-nist-cdf-profile.md](architecture/03-nist-cdf-profile.md), `third_party/nist-cdf/` |
| `twinforces/ringmaster` plugin | GitHub repo does not exist; session used installed grokdevprompts Ringmaster pack v0.2.3 | this log |
| (gist never named in the quote) | Election-rules baseline lived in gist `d99236e3da06118ee14506f6979997e5` (2026-11-27 #7) | [sources/election-infrastructure-gist.md](sources/election-infrastructure-gist.md) |

---

## Session decisions without their own architecture note

These were decided in the Architect session and are **not** duplicated as 15–23. If one grows teeth, promote it to a numbered note.

**Repo and process**

- Public GitHub `twinforces/zte`. Independent git in `~/Development/zte`; do not touch the unused parent `~/Development` git.
- Architect first; no application implementation in this pass.
- Grok usage ≤ 10%: stop new implementation and summarize (session rule from the prompt; not a runtime feature).

**Closed as not product work (was leftover prompt nouns)**

- Precinct mirror WAN: operational (sneakernet / internet / Fabric). [06-registration.md](architecture/06-registration.md).
- Notifications: mobile OS APIs; `NotificationDriver` is a thin wrap.
- Synthetics: test fixtures, not a generator product.
- Per-service red-team twins: not table stake. Known *attack scenarios* are [RED_TEAM.md](RED_TEAM.md) (gist already-run list). Lookalike official sequences: designer reject. Shirt / sole-office are IRL. Want DETECTED-row unit tests.
- Observer bodies: `SubmitObserverReport` is enough.
- Assisted marking: [VRA §208](https://www.law.cornell.edu/uscode/text/52/10508) + gist; do not invent.
- Ballot-qualified `party_id` list: election definition. [27-government-decisions.md](architecture/27-government-decisions.md).
- Freeze cutoff: legislative trade-off (7-day possible vs time to notice a roll hack).
- Operator knobs (`alpha`, SLA): public, not harness-owned.
- Fabric version pin: implementation detail.
- Vote-for-1 tie epsilon: **half the fill threshold** ([21-governance-knobs.md](architecture/21-governance-knobs.md)).
- Official console vs web stack: still undecided, not blocking. [17-languages.md](architecture/17-languages.md).

**Said once, easy to lose**

- YAML on disk is pretty **flow** `{}` `[]`, 2-space indent, wrap at 100 columns; JSON on the wire is compact. Aliases are graph pointers. A huge file means huge data.
- Unique pointer in the data space is **class + UUID**. Ledger facts are [UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-7). Printed sheet `U` is random [UUIDv4](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-4) (v7 would timestamp the paper). [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) names file bytes.
- Canaries (later lock): walk-up at precinct; hourly physical envelope; page-id after commit; paper wins spoiler speech. Coupons/Patriots were an overlay, not the table stake. [23-canary-oracle.md](architecture/23-canary-oracle.md)
- Official keys (later lock): [FIPS 201-3](https://doi.org/10.6028/NIST.FIPS.201-3) PIV; token unlocks the key. [25-auth-piv.md](architecture/25-auth-piv.md)
- Bibliography: [sources/REFERENCES.md](sources/REFERENCES.md).
- Public first-name frequencies (later lock, belongs in the gist): loose sex proxy beside last-name ethnicity proxy.
