# 03 — NIST CDF profile

## Why

NIST already modeled US contests, geography, voter-record interchange, cast vote records, ballot layout, and election event logs. Cribbing those JSON schemas keeps ZTE interoperable with [VVSG 2.0](https://www.eac.gov/voting-equipment/voluntary-voting-system-guidelines)-oriented tooling and stops us from inventing a private dialect. ZTE still has invariants NIST never had (image-only scanners, soft-delete-only, canaries, triple count). Those are extensions, not forks of the NIST files.

Unmodified snapshots: [third_party/nist-cdf/NOTICE.md](../../third_party/nist-cdf/NOTICE.md). Official PDFs and DOIs: [REFERENCES.md](../sources/REFERENCES.md). ZTE types: [docs/contracts/zte-extensions.json](../contracts/zte-extensions.json).

Wire format is JSON. Do not expose NIST XSD on CQRS endpoints.

## Mapping

### VRI ([SP 1500-102](https://doi.org/10.6028/NIST.SP.1500-102)) — registration

Use `VRI.VoterRecordsRequest` / `VRI.VoterRecordsResponse` (and related lookup types) for roll commands and queries, precinct-oriented records, and oracle-shaped eligibility lookups.

**Required in ZTE profile:** stable voter record id; jurisdiction/geopolitical identifiers that also appear in ERR; UTC timestamps on mutations. Clerk Register posts a `VRI.Voter` plus record/request fields on `ZTE.RegisterVoter`. Residence is a numbered thoroughfare (number, street, city, state, ZIP), not the full FGDC GIS tree. Address lat/long uses NIST `AddressLatitude` / `AddressLongitude` and `VRI.LatLng` **unrounded**. ZTE adds `colocator` (`LL:` rounded to 0.0001° for a building grid) on the official record, not the public board. Parallel `ZTE.Address` rows (`address_type`, `master_id`, `canonical_address`) and `ZTE.Geocoding` follow the 990tools pattern: uses of a place, not a rounded point on the voter. Query `AddressUses`. Other published election schemas: [SCHEMA_SUPERSET.md](SCHEMA_SUPERSET.md). Party on the voter is `VRI.Party` (`Name`, `Abbreviation`) chosen from this election's catalog. Inactive status is still a new fact, not an erase.

**Forbidden:** interpreting any VRI status as physical erasure. A "removed" or inactive status is a new fact with `ZTE.SoftDeleteAttribution` (`valid=false`). The previous facts remain on the ledger.

### ERR v2 ([SP 1500-100r2](https://doi.org/10.6028/NIST.SP.1500-100r2)) — election definition and public aggregates

Use `ElectionResults.ElectionReport` for pre-election definition (contests, candidates, ballot styles, geopolitics) and for **public aggregates**. Clerk admin: `DefineContest` / `DefineOption` / `DefineParty` / `DefineReportingUnit` / `DefineOffice` / `DefineElectionAdministration` / `DefinePollingLocation` / `DefineHeader` / `DefineCoalition` / `RecordPartyRegistration` (kinds `candidate_office`, `initiative`, `proposition`, `retention`, `party`, `straight_party`, `party_preference`, `activation`) as a **government clerk** task, not 3-of-5. Parties are this election's catalog. Closed primaries store NIST `PrimaryPartyIds` on the contest. `AssignStyleContest` maps those contests onto a precinct ballot style (local measures do not appear everywhere). Layout then filters by `party_id` so a Democratic voter does not see the Republican nominating race. That is **not** VRI and not `RegisterVoter`. Night close publishes ERR `BallotCounts` (election-day / absentee-mail / provisional / total) from door facts, not from the scanner. Conscious refusals: [NIST_NO.md](NIST_NO.md). Last-name and first-name frequencies are `ZTE.LastNameFrequencyReport` and `ZTE.FirstNameFrequencyReport` published beside ERR contest totals, not inside a forked ERR schema. Last name is a loose ethnicity proxy; first name is a loose sex proxy. Counts only.

**Forbidden on scanners:** `ElectionResults.ContestResult` or any counts.

### CVR ([SP 1500-103](https://doi.org/10.6028/NIST.SP.1500-103)) — counter output only

Use `CVR.CastVoteRecordReport` as the output of `CounterDriver` and as input to the public validation suite.

**Forbidden on `ImagingDriver`:** any CVR type, `CVR.CVRContest`, annotations that interpret marks.

Ordinary CVRs must not include voter ids. After reveal, canaries may carry `ZTE.OracleLink` on a wrapper, not by stuffing voter ids into NIST CVR fields. Identified test ballots are retired.

### Ballot Definition ([SP 1500-20](https://doi.org/10.6028/NIST.SP.1500-20)) — designer

Use `BallotDefinition.BallotDefinition` for grid, registration marks, contest geometry. ZTE adds `ZTE.SelectionRegion` for the only pixels where a choice may appear. Emoji sequences are `ZTE.EmojiSequence` on the ballot style, not a NIST class. YAML authoring/export is allowed (`PublishBallotDefinition` writes a pretty flow forest); the CQRS interchange is JSON. Published books are templates (`style_id/p{page}`); a printed sheet stamps `U`.

### Election Event Logging ([SP 1500-101](https://doi.org/10.6028/NIST.SP.1500-101)) — election-meaningful events

Use `EventLogging.Event` (and device envelope) for official console actions, driver-visible election events, and ledger-adjacent audit events. Command `RecordElectionEvent`; query `ElectionEventLog`. GELF/Graylog remains for ops logs. Do not dump stack traces into EEL. Inspect any record’s ink with official query `RecordHistory` (who / what / when / why). That join is not Fabric key versioning.

VRI participation and ballot-request outcomes are live enrolled facts (`RecordVoterParticipation`, `RecordBallotRequestResponse`), not 3-of-5. Query `VoterParticipation` and `VoterRecordResults`.

## Profile enforcement (later)

Python harness validates instances against vendored draft-04/07 schemas, then against ZTE predicates (no CVR on image capture, no hard delete, UTC, PNG-only imaging metadata). Red-team twins try to violate the predicates.

## Sources

- [NIST Voting CDF publications](../sources/REFERENCES.md#nist-voting-common-data-format)
- [VVSG 2.0 (EAC)](../sources/REFERENCES.md#voluntary-voting-system-guidelines-eac)
