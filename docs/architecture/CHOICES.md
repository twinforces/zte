# Canonical design choices (with why)

This is the posterity index. **Invariants** stay in [00-invariants.md](00-invariants.md). **Open items** stay in [14-open-questions.md](14-open-questions.md). This file records *what we deliberately picked*, *why*, and *what we refused*. Detail lives in the numbered notes.

If this list and a later commit disagree, the later architecture note plus git history win. Do not "fix" a rejected option back in because the original prompt still names it. Historical prompt: [ORIGIN-PROMPT.md](../ORIGIN-PROMPT.md) (not the spec). Portable rules: [election-infrastructure gist](../sources/election-infrastructure-gist.md) (#17). Known attacks: [RED_TEAM.md](../RED_TEAM.md). External standards and statutes: [REFERENCES.md](../sources/REFERENCES.md). Stack picks in this file are session implementation.

## Ground truth and process

| Choice | Why | Refused | Note |
|---|---|---|---|
| Paper is ground truth | Digital artifacts are evidence about paper. A DRE total is not an election. | Direct electronic voting as ground truth | [00](00-invariants.md) |
| Election office is toxic by default | No role gets a correctness privilege. Office-issued canaries would be self-graded. | Trust the clerk; NGO as bless-gate | [02](02-trust-model.md), [23](23-canary-oracle.md) |
| Ordinary ballots stay secret | Only rate-limited canaries and identified test ballots are linkable. | Personal contest view for every voter | [11](11-clients-mvvm.md) |
| Soft-delete only (`valid=false` + who/when/why) | Hard erase is how evidence disappears. A real purge is presidential / act-of-Congress class, not a button. | GDPR-style hard-delete in product | [00](00-invariants.md) |
| Never destroy original images | Public ordinary images are canonical filled-bubble substitutions. Substitution is a recorded fact. Auditors see original + cleaned. | Silent crop; destroy after clean | [08](08-capture.md), [19](19-wire-ballot.md) |
| Scrub = **cached style + overlay `U` + WireBallot occupancy** | Print already rastered the face. Public replace uses that page, not ink from the camera. | Crop/blur the scan; a second typesetter for “clean” ballots | [07](07-ballot-production.md), [08](08-capture.md) |
| Stray marks outside selection regions: none allowed | Detection, not silent ignore. Marks live in ballot-definition boxes. | Crop and count | [00](00-invariants.md) |
| Scanners emit images only (PNG + device + UTC) | A scanner that tallies is a counter you cannot independently re-run. Scanning ≠ counting. Any qualifying sheet-fed scanner may image. | Contest totals or CVR on the scanner | [08](08-capture.md) |
| Precinct close: **1 person = 1 successful vote**; **door ≈ paper ≈ processed sheets** | Public count is unique persons with one counted commitment. Voids/spoils/walk-aways/provisionals are logs. Keep EAC sheet buckets. Last election: 1000 through the door, machine said 1005 votes. | Counting VOID as a vote; reconciling against scanner contest totals | [08](08-capture.md), [10](10-audit-ops.md), [29](29-ballot-reconciliation.md) |
| **In-person overrides mail** | Showing up is more commitment. Join on `person_id`; two `U`s are the expected absentee case. Same printed `U` twice stays `DuplicateSheetEvent`. Night mail totals are preliminary; `ReconcileAbsentee` publishes the delta. | First-check-in-wins across mail and door; HAVA provisional as the mail-vs-door bucket; silent rewrite of the night tape | [29](29-ballot-reconciliation.md), [08](08-capture.md) |
| Live dual-scan agrees on **vote boxes** | Cameras disagree on dust. The election is mark / no-mark (`ZTE.WireBallot`). Vendor qualification: 300 dpi, 2 px fiducials, 1 px boxes, 1-pixel stretch grid + glyph test. | Pixel identity as the live contract; pick-one on mismatch | [19](19-wire-ballot.md) |
| Many implementations, many languages | A single stack is a single bug. Protocols are language-independent. Python is the Mac test harness. | One blessed language; proto-only types | [17](17-languages.md), [04](04-cqrs.md) |
| Detection is enough | Software publishes the cheat and the actors. Mulligan is **government**. Bad actors still pay. | Auto-void the race; silent continue | [10](10-audit-ops.md), [18](18-policy-out-of-band.md) |
| Physical shuffler at capture; lab PNG feeder for tests; virtual at count | Hopper is **hands riffle** (~5 cycles into 6 piles). CL6 lever gathers one sheet from each bin (manual 6-set). Automatic collators are high four figures. \(k \sim U\{2..n\}\); no process log. Virtual shuffle at count. | Software as the live precinct hopper; treating the CL6 lever as a riffle; prime-step as a SKU; logging “always five”; collator motor as a random oracle; counters see raw scan order | [26](26-shufflers.md) |
| Print: **IPP / AirPrint** of the cached-style PDF | Same geometry as the PNG overlay. CUPS `lp` is the Mac path. | HTML-to-printer as geometry; a tallying print API | [07](07-ballot-production.md), [PrintDriver](../contracts/drivers/PrintDriver.md) |
| Scan: **eSCL / AirScan** images only | Public LAN scan already returns pictures, not races. JPEG becomes PNG. | Vendor contest totals; XML on CQRS | [08](08-capture.md), [ImagingDriver](../contracts/drivers/ImagingDriver.md) |
| Canary page key **`SHA-256(C \|\| U)`** | Slip QR is `C`. Paper is `U`. Booth selfie of `U` is not a lookup. Envelope still meters. | `U` or voter-record id as the only key; storing bare `U` on the claim | [22](22-identity.md), [23](23-canary-oracle.md) |
| Test ballots via external oracles + physical shuffler | Scanners must not know which sheets are tests in advance. | Office-printed "test mode" | [07](07-ballot-production.md) |
| Ballot face: **list → standard grid**; paint from Ballot Definition numbers | Contests in, fiducials / `U` barcode / names / ovals out. Legible and decent-looking is human factors on that function. Tweaks republish coordinates. | Chromium/HTML as geometry; butterfly/stagger; oval that is not a `SelectionRegion` | [07](07-ballot-production.md) |
| **Always paginate**; pack as many races as fit | Paper is expensive. Overflow is not an error; it is the next sheet. QR is `U/p{page}` so sheets differ. | One-page-or-reject; sparse pages; Chromium print pagination | [07](07-ballot-production.md) |
| **Layout hints** on the **precinct ballot style** | Local initiatives change which races fit on a sheet. Catalog contests hold default hints; `AssignStyleContest` membership and overrides are per precinct. Same grid function; not the same page breaks. | One county-wide pagination; gist “same layout every precinct” read as identical contest lists; butterfly/stagger | [07](07-ballot-production.md) |
| Write-in = **occupancy oval** + handwriting crop | `mark` means the box was used. Text is not on the public wire ballot. Counting later: crop, pre-registered list, parallel humans. | Optical character recognition; putting names on the public wire ballot | [07](07-ballot-production.md), [09](09-counting.md) |
| Counter suite: **WireBallot + filled-bubble PNG**, shard by contest | Independent counters must agree on boxes. Naive `2^n` of a whole style explodes. | Pixel-identity fixtures; one giant 2^all-boxes job; handwriting on the public image | [07](07-ballot-production.md), [19](19-wire-ballot.md) |
| **Paper generation ⇒ hand-count milestone** | Official stock is enough to canvass. Digital count is later, not a gate. | Software counters required before any real count | [07](07-ballot-production.md), [09](09-counting.md) |
| **Demo gallery** is captured stills of `/`, `/official`, plus the **complete Swagger UI** from `zte-cqrs.yaml` | Show projected-user glass without a live hosted election. Lectures behind `?lab=1`. Live URL is [twinforces.github.io/zte](https://twinforces.github.io/zte/) ([swagger](https://twinforces.github.io/zte/swagger.html)). | Shipping RN/Flutter “just for screenshots”; treating the gallery as a voting system; lab chrome on voter stills; a cropped `/docs` still as the only API | [11](11-clients-mvvm.md), [demo](../demo/) |
| Unnamed clones get an **Elasticsearch-era comic-book name** | Fun distinctive labels for demo options and fixture shards, same trick as old node names. Not legal ballot identifiers. | Marvel as an official candidate catalog; silent reuse of a spent name | [clone names NOTICE](../../third_party/elasticsearch-names/NOTICE.md) |
| Test **initiatives** draw public-domain poem and Shakespeare lines | Arbitrary test ballots need measures as well as candidates. Out-of-copyright quotations only. | Copyrighted verse; silent fake statute text | [public-domain lines NOTICE](../../third_party/public-domain-lines/NOTICE.md) |
| Contest admin **shows the resulting ballot section** | Definition and layout are one clerk loop. Add an option, see the oval on the same `/official` page. | Separate layout app; JSON-only preview with no face | [07](07-ballot-production.md) |
| Print: **cache the style page**, overlay `U` / QR | Same ovals every sheet of a style. IDs are a layer, not a second layout. That invariant ink is also a registration field (mask overlay, oval interiors, write-in crops). | Re-typeset the whole letter per `U`; souvenir billboard `U`; treating only the two fiducials as known paint | [07](07-ballot-production.md), [08](08-capture.md) |
| **PublishBallotDefinition** YAML forest + JSON snapshot | Freeze geometry for printers and counters. Template barcode is `style_id/p{page}`. | YAML on REST; unpublished live-only paint as the official definition | [07](07-ballot-production.md), [20](20-yaml.md) |
| Emoji: **only when names in a contest are similar**; then party + candidate + uniqueness; allow-list **one Smileys glyph**; designer rejects missing or colliding sequences | Distinct names are enough. Fake Dan Sullivan is the case. Two smiles are the same category. Shirt remains IRL statute. Example list is not the law. | Glyphs on every option; unstructured decoration; Unicode free-for-all; two faces on the list | [28](28-emoji-sequences.md) |

## Data formats and identity

| Choice | Why | Refused | Note |
|---|---|---|---|
| [NIST Voting CDF](../sources/REFERENCES.md#nist-voting-common-data-format) JSON (VRI, ERR v2, CVR, EEL, Ballot Definition) | US contests, geography, CVR, layout already modeled. Interop beats a private dialect. ZTE invariants are extensions, not forks of vendored files. Serve every class that can be a fact without breaking those invariants. | Invent our own election XML/JSON; implement refused classes (XML wire, scanner CVR, OCR write-ins, signature pixels, FGDC GIS novel, DRE, hard-delete) | [03](03-nist-cdf-profile.md), [NIST_NO.md](NIST_NO.md) |
| CQRS REST + **compact JSON** (required); gRPC optional second binding | Commands vs queries. JSON/NIST documents stay canonical. gRPC RPCs are `Command`/`Query`; documents stay in `json_body`. | XML, SOAP, YAML-on-REST; proto-only election types | [04](04-cqrs.md), [zte-cqrs.proto](../contracts/grpc/zte-cqrs.proto) |
| **Every Command is a transaction** | Partial writes on a ledger are worse than bad SQL rows. The UI is HTTP-stateless and people close the laptop after Submit. | Browser-orchestrated call 1, call 2, call 3; uncommitted tree only in the laptop | [04](04-cqrs.md), [election_graph.md](../services/election_graph.md) |
| Clerk web: **[grumpy-react](https://github.com/twinforces/grumpy-react)** | HTML is always a string; a type formats/validates/sorts. A list of key paths is a typed table; pencil copies a working copy onto a form. First widget to need precincts fetches (spinny); Create and Design share the TTL. Generation gap: OpenAPI writes the base; clerk help is a subclass. Form rows show errors and help. | Handlers per field; refetch “give me the precincts” from every desk; a second validation dialect; hand-edit generated files; SQL update / hard-delete behind the pencil; keep the generic UI kit inside the election repo | [11](11-clients-mvvm.md), [grumpy-react](https://github.com/twinforces/grumpy-react) |
| Pretty **flow-style YAML** on disk (`{}` `[]`, 2-space, wrap at 100) | Forests (many roots), class tags, aliases as **graph pointers**. A DB can be a YAML file. Tools emit formatted flow, not one-liners or indent-only block. Read any legal YAML. | XML; JSON-only files; runtime tags (`!!python/object`) | [20](20-yaml.md) |
| [UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-7) **ledger** keys; unique pointer is **class + UUID** | Time-ordered facts, no central sequence. Mint before persist. | Serial ints; UUIDv4 as the ledger default; DB-assigned ids | [22](22-identity.md) |
| Ballot sheet **`U` is random [UUIDv4](https://www.rfc-editor.org/rfc/rfc9562.html#name-uuid-version-4)** | UUIDv7 carries a timestamp. A photo of the QR would leak mint time. | Printed UUIDv7; a second hidden v7 behind `U` | [22](22-identity.md), [07](07-ballot-production.md) |
| Issued QR = **sign(U + page + style + geometry)** | Authenticity of stock. Raw `U` is identity only. Signing a UUIDv7 still leaks mint time. | Unsigned QR as proof of office issue; UUIDv7 in the QR | [07](07-ballot-production.md) |
| [SHA-256](https://doi.org/10.6028/NIST.FIPS.180-4) of **stored file bytes** (lowercase hex) | Names the bytes in object storage. Distinct from object id. | MD5; hash of a canonicalized tree instead of the file | [00](00-invariants.md) |
| Time: UTC everywhere, [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) on the wire | One clock domain. No local-offset election facts. | County local time as stored truth | [00](00-invariants.md) |

## Stores and buses

| Choice | Why | Refused | Note |
|---|---|---|---|
| **DuckDB** (embedded file) for local non-ledger working sets | Permissioned truth is already on the ledger. A county-wide SQL server is extra ops and extra surface. Rebuild the file from ledger + object store if it dies. One writer per file. | Postgres as always-on local DB | [24](24-local-store.md) |
| **Hyperledger Fabric** as first ledger impl | The *principle* is append-only dual-control ink (double-entry). Fabric exists. Port is `LedgerDriver`. **Jepsen tests the port**, not the brand. First slice is a laptop nemesis. In theory any crypto ledger can implement the port; **the ink is the thing, not the brand details.** | SQL as ledger; skip Jepsen; extra DuckDB/Fabric folders as a cluster; tally on a public chain (Ethereum, Hedera); HashSphere-style zk-hidden election facts; Hedera council or HBAR as 3-of-5 | [05](05-drivers.md), [13](13-jepsen-ledger.md) |
| Fabric MSP/TLS is the **Crypto Fairy** on the ledger adapter | Behind-the-scenes crypto proving who/what/where ([zero-trust-elections.grok.me](https://zero-trust-elections.grok.me)). A laptop `peer` exercises the adapter. Paper, 3-of-5, PIV, observers, and door≈paper remain the public offer. Native 2.5.16 binaries, no Docker. Hosts run `zte-ssl-platform`: invalid signatures must fail. | MSP instead of PIV as the writer protocol; one-peer dual-control as production; treating fairy dust as the jobs/paper story; treating a happy-path handshake or a FIPS sticker as goto-fail coverage | [25](25-auth-piv.md), [31](31-ssl-platform.md), [13](13-jepsen-ledger.md), [native lab](../../infra/fabric/native/) |
| **OpenSearch** for public bulletin board / search | Continuous public aggregates plus last-name and first-name frequencies. Not the permissioned ledger. | Putting public search on Fabric or DuckDB | [01](01-system-context.md) |
| **Redis Streams** for async fan-out | Counties already run Redis. One process covers cache, canary rate tokens, and job streams. CQRS HTTP remains the API. Prefix `zte:`. AOF + replica before a real election. | NATS / JetStream in the production stack; bus as second API | [16](16-bus-nats-vs-redis.md) |
| Narrow **drivers** for every external dep | Tests swap fakes. Implementation of a CQRS API is indistinguishable from any other. | Calling Fabric/OpenSearch from Views; a product synthetic farm | [05](05-drivers.md) |

## Languages and clients

| Choice | Why | Refused | Note |
|---|---|---|---|
| Preference: **C++ Boring Image Rectangles, Go, Rust, Python, JavaScript**; Swift/Kotlin clients | First copies on a Mac. More implementations of each driver are a feature. Python for harness. | One language everywhere | [17](17-languages.md) |
| Triple counters: **C++, Go, Rust** (that order) | Independent codebases on the same published image set. | Sharing a mark classifier; shared JPEG decode in Boring Image Rectangles | [17](17-languages.md) |
| Web: **React + Tailwind** | Matches the View layer we will test via ViewModels, not via CSS frameworks as business logic. | Electron wrapping RN | [11](11-clients-mvvm.md) |
| Mobile: **native Swift iOS, native Kotlin Android** (product). **Demo is web-only** until asked. | AI assist makes two native UIs cheaper than fighting a cross-compiled toolkit. Shared **contracts** and Python VM vectors, not a shared UI codebase. Phone apps wait; `/` and `/official` are the demo. | React Native, Flutter; shipping RN “just for the demo” | [17](17-languages.md), [11](11-clients-mvvm.md) |
| M-V-VM; heavy Model and ViewModel tests | Election rules do not live in widgets. | Fat Views; RN "one codebase" | [11](11-clients-mvvm.md) |
| Ordinary personal view: **ACK only** | Marks confirmable only with **ballot id**. Ordinary voters never get the id. Canaries do (after commit). | Handing ballot id or checksum to everyone; voter-record id as checksum key; audio souvenir | [11](11-clients-mvvm.md), [23](23-canary-oracle.md) |

## Endorsement, canaries, governance

| Choice | Why | Refused | Note |
|---|---|---|---|
| Authorize a **published command matrix** | Policy is role × command × precinct scope × current status × live/pending/provisional. Dual Go/Rust refuse the same matrix. Cedar/Rego may test that matrix; they are not a county PDP. Seats exist only to co-sign. | VVSG admin who rewrites roles; Zanzibar/OpenFGA per voter; POSIX/IAM GRANT on the roll; Fabric EP as the product | [15](15-endorsement.md), [25](25-auth-piv.md) |
| **Mostly one** live enrolled key; pending m/n is versioned | Day-to-day clerk work is one PIV, immediately live. Remaining toxic roll/knob cases wait for `ZTE.EndorsementPolicy` `m`/`n` (default 3 and 5 in [command-matrix.json](../contracts/command-matrix.json)). Tightening a command later is a versioned fact, not a silent compile. | Pretending every POST is pending m-of-n; compiled 2-of-3; timeout as yes; drop M to finish | [15](15-endorsement.md) |
| Election definition is a **government clerk** task | Typesetting contests is boring office work. The toxic case is the **roll**. | 3-of-5 on every Mayor name; party keys writing ballot geometry | [15](15-endorsement.md), [07](07-ballot-production.md) |
| **Party catalog** is this election's data | NIST already has Party. Clerks `DefineParty`. Closed primaries use `PrimaryPartyIds`. Options pick a catalog abbreviation. | Builtin D/R table; free-text party as the only clerk UI | [03](03-nist-cdf-profile.md), [07](07-ballot-production.md) |
| Persist **unrounded** NIST lat/long plus **colocator** `LL:0.0001°` and parallel **Address** / **Geocoding** | Geocode is slow. The point stays full precision. 0.0001° is a grid string for equality (990 `master_id` uses). Fail is a **bad** status. Not on the public board. | Rounding the stored coordinate; 2D range scans; publishing the point | [03](03-nist-cdf-profile.md), [SCHEMA_SUPERSET.md](SCHEMA_SUPERSET.md), [06](06-registration.md) |
| Clerk card → **seat, role, email** | Hardware is identity. Email is how you reach the human. Revoke is the password change. | Clerk password tables; forgot-password for PIV | [25](25-auth-piv.md) |
| Precinct **scope in the service**; `*` is a troubleshooter | Isolation is not a later detective story. `hardware_keys.precinct_scope` is `*` or a precinct list. Out of scope is `403 out_of_scope`. | County RBAC as a second product; hoping an auditor notices Bill | [15](15-endorsement.md), [25](25-auth-piv.md) |
| **CompensateCommand** is append-only rollback | No hard-delete. A live gov key records `ZTE.Compensation` and soft-deletes (or supersedes) the target so a `*` write or a mistake can be undone in software. Query `Compensation` is the audit list. | Hard erase; “we will write a rollback later”; compensating by editing the original fact | [15](15-endorsement.md), [10](10-audit-ops.md) |
| **Withholding is an attack** (public, timed) | Silence is not consent. SLA seconds are a knob. Status-quo / expand-N / freeze are outcomes. | Wait forever; treat missing sig as approval | [15](15-endorsement.md) |
| Canary **hourly envelope** at the precinct | Gist: walk-up, staff meter. Physical slips beat chaincode mint. Slip is one QR (`C`). Claim stores `SHA-256(C \|\| U)`, not `U`. Reveal after image commit. Paper wins spoiler speech. | Unlimited page-id; office-picked canaries; required Patriots chaincode; storing bare `U` on the claim; `C` on the ballot | [23](23-canary-oracle.md), [22](22-identity.md) |
| RLA `alpha`, endorsement SLA, mark-fill threshold: **operator knobs, public** | Political and empirical numbers must not hide in headers or in the Python harness. Changing a knob is a 3-of-5 fact on the bulletin board. | Compile `0.05` / 50% fill as law; secret harness-only numbers | [21](21-governance-knobs.md) |
| Start mark threshold **10%**; vote-for-1 **most filled**; tie epsilon **half the threshold** | Voter-intent generous (check, X, weak pencil). Close fills (within 50% of the threshold, so 5% fill at default) are a tie, not a silent pick. | 50% fill as the mark floor; compiled `0.02` epsilon | [21](21-governance-knobs.md) |
| Policy, fines, decoy ban: **documented, not coded** | Software must not ship decoy features. Courts and statutes own penalties. | Encode double-cost fine as a payment API | [18](18-policy-out-of-band.md) |

## Ops, license, auth

| Choice | Why | Refused | Note |
|---|---|---|---|
| **MIT** | Public review of an election system should not trip on a copyleft maze. | Proprietary; delayed license | README |
| Native binaries on the laptop; Compose optional | Docker Desktop on a laptop is memory thrash. Doctor/bootstrap, Fabric native, Grafana native. Compose is an extra sink stack for machines that can spare RAM. | Requiring Docker to run CQRS or look at a dashboard | [compose](../../infra/compose/), [grafana native](../../infra/grafana/native/), [ops/bootstrap.md](../ops/bootstrap.md) |
| Kubernetes not on the precinct laptop | No technical veto of k8s except it is slow to operate. Fine later for a funded observer/bulletin cloud. Not a control plane over clerks. Not v1 product. | Treating “no Kubernetes” as a crypto invariant; k8s as election-night ink | CHOICES; [14](14-open-questions.md) |
| GitHub Actions | Public CI on the public repo. | Private-only contract checks | `.github/workflows` |
| GELF → Graylog; Micrometer/Dropwizard-style metrics; OTel → Grafana Tempo | Every CQRS and driver boundary is observable. Port is `ObservabilityDriver`. Default sink is **Null** (nowhere). Grafana may be **native** or Compose. Command×PIV `by_actor` is the hostname exception. Tattle after the chart. | Logs as the only audit; importing Grafana/OTLP from handlers; Docker required for a dashboard; voter ids as tags | [12](12-observability.md), [30](30-ledger-audit.md), [ObservabilityDriver](../contracts/drivers/ObservabilityDriver.md) |
| Command journal vs store auditor (Go) | World state is a cache. Uncommanded keys are DETECTED. One verifier language. | Treating CouchDB as the roll; three CRLs | [30](30-ledger-audit.md), [ops](../ops/ledger-audit.md) |
| Official auth: **[FIPS 201-3](https://doi.org/10.6028/NIST.FIPS.201-3) PIV** (YubiKey/CAC unlocks the key) | Whatever DoD does: NSA-evaluated hardware, PIN/biometric unlock. Same *idea* as Fabric MSP, not a Fabric product. Platform **passkeys** are a disclaimer-heavy placeholder (signatures not verified), not voter login. | Shared clerk passwords; treating YubiKey as a ledger brand; inventing a writer protocol; replacing PIV with iCloud sync | [25](25-auth-piv.md) |
| Assisted marking | Already [VRA §208](https://www.law.cornell.edu/uscode/text/52/10508) + gist. Software logs. | Invent a booth protocol | [10](10-audit-ops.md) |

## Explicitly not in the product

- XML on the CQRS wire (NIST XSD is not an endpoint).
- Scanner-side contest totals.
- DRE as ground truth.
- Optical character recognition of write-ins.
- Hard-delete buttons.
- React Native / Flutter.
- Postgres as the local store.
- NATS in the production bus.
- Language-runtime YAML tags.

## Still owed (not silent defaults)

See [14-open-questions.md](14-open-questions.md): Fabric version pin. Tie epsilon is `0.5 * mark_fill_threshold`. Freeze cutoff remains legislative. The party list is `DefineParty` for this election, not a silent D/R default.
