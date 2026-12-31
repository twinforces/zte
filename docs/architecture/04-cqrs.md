# 04 — CQRS (language-independent protocol)

## Why

Commands change permissioned facts or enqueue physical-world jobs. Queries never do. Mixing them invites "GET that deletes a voter." Named commands and queries mean every service, including red-team twins, is interchangeable behind the same contract. The **documents** are JSON ([NIST CDF](../sources/REFERENCES.md#nist-voting-common-data-format), YAML-on-disk compiled at ingest). The **RPC** can have more than one binding.

## REST + JSON (required public binding)

- Compact JSON bodies. No XML, no SOAP, no multipart except documented image ingest that immediately becomes an object-store id. YAML forests author fixtures; ingest emits JSON. [20-yaml.md](20-yaml.md).
- `POST /commands/{name}` and `GET /queries/{name}` as in [zte-cqrs.yaml](../contracts/openapi/zte-cqrs.yaml).
- Browsers, OpenSearch, and citizen clients speak this. Do not make a hardware token or a phone talk protobuf-only.

## gRPC (optional second binding, not a replacement)

Worth doing **later**, not instead:

- Fabric's own control plane is already gRPC. Polyglot counters and ledger adapters like generated stubs.
- Protobuf is a binding of the **same** command/query names. JSON Schema / NIST JSON remains the canonical type for election documents. Do not let `.proto` become a private dialect that cannot round-trip VRI/ERR/CVR.
- Practical shape: protobuf + Connect or grpc-gateway so one IDL emits gRPC **and** JSON. If a type cannot be expressed as the JSON we already publish, the proto is wrong.
- Cost: browsers need a proxy; public bulletin board stays JSON; debugging a county laptop is `curl` unless we keep REST.

**REST + JSON remains required.** The optional gRPC binding is `docs/contracts/grpc/zte-cqrs.proto` (`Command` / `Query` RPCs; election documents in `json_body`). The original FastAPI prototype still forwards gRPC in tests so meters stay `command.{Op}` / `query.{Op}`. Do not put ids on RPC names. Public bulletin board stays JSON.

## Rules

- Every command and query records Micrometer/Dropwizard-style metrics and an OpenTelemetry span via `ObservabilityDriver` (default Null sink). Meter name is `command.{Op}` / `query.{Op}` from the middleware, not a per-handler call and not the URL path.
- Idempotency keys on commands that might be retried (registration mutations, image commit).
- Time fields are UTC [ISO-8601](https://www.iso.org/iso-8601-date-and-time-format.html) / [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html).
- Errors use the shared envelope (`ZTE.Error`).
- Read models for the public may lag; the bulletin board says `as_of` on every aggregate.
- **Every Command is a transaction** (table stake). One POST: preflight, then append/enqueue all side effects or withhold. Nested helpers (`SubmitElectionDefinition`) share that outer transaction. Do not ask the browser to sequence commands. A closed laptop after Submit is the expected client. Failure is withhold, not hard-delete. [20-yaml.md](20-yaml.md), [election_graph.md](../services/election_graph.md).
- Command HTTP stamps `client_ip` (ASGI peer, not `X-Forwarded-For`) and `user_agent` onto facts. The browser does not send those as truth. Queries never append them. This is clerk-glass inventory, not a voter lookup oracle.
- **Graph writes:** `SubmitElectionDefinition` is the multi-object case of that rule: one JSON forest of definition leaves, including pointers to objects that only exist in this request.

## Command vs query ownership (sketch)

Commands (examples): `EnrollHardwareKey`, `RevokeHardwareKey`, `RegisterVoter`, `SoftDeleteVoter`, `BeginPasskeyChallenge` / `FinishPasskeyRegister` / `FinishPasskeyUnlock` (PLACEHOLDER; signatures not verified), `SubmitElectionDefinition`, `RecordCanaryClaim`, `RevealCanary`, `CommitImagePair`, `RecordCheckIn`, `RecordBallotIssued`, `RecordWalkaway`, `RecordSheetVoid`, `RecordUncountableSheet`, `RecordProvisionalHeld`, `RecordMailReceived`, `RecordSignatureReview`, `RecordMailCounted`, `RecordBallotInterpretation`, `RecordVoterContact`, `ReconcileAbsentee`, `RecordImageSubstitution`, `PublishImages`, `RecordCounterReport`, `RecordVirtualShuffle`, `CropOccupiedWriteIns`, `RecordWriteInMarks`, `RecordWriteInCure`, `DrawRLASample`, `ExpandRLASample`, `RecordRLAComparison`, `TriggerMulligan`, `SubmitObserverReport`.

Queries (examples): `PersonalStatus`, `HardwareKey`, `Eligibility`, `Aliveness`, `OfficialVoterRecord`, `RecordHistory`, `PublicAggregates`, `SystemIdentification`, `SignedHashValidation`, `HardwareInventory`, `LastNameFrequencies`, `FirstNameFrequencies`, `ImageSet`, `PublishedImageSet`, `ScanDisagreement`, `StrayMarkEvent`, `DuplicateSheetEvent`, `BadSheetSignature`, `ImageSubstitution`, `PrecinctClose`, `CardInventory`, `AdjudicationLog`, `MarginalMarkQueue`, `CloseContestGallery`, `LogicAndAccuracy`, `ProofingReports`, `VoterSheetJoin`, `JoinThrottleEvent`, `AbsenteeReconciliation`, `MailEnvelopeQueue`, `BallotReviewQueue`, `UncountableSheets`, `CounterAgreement`, `CounterDisagreement`, `OccupancyWires`, `VirtualShuffle`, `Mulligan`, `OccupancyTamper`, `WriteInMarks`, `WriteInDisagreement`, `WriteInCureQueue`, `WriteInNameHints`, `RLASampleBias`, `RLADiscrepancy`, `RLAPaperDisagreement`, `CanaryPage`, `CanaryEnvelopeStatus`, `RLASample`, `ObserverReportIndex`.

Payload `$ref` NIST definitions where they exist; otherwise `zte-extensions.json`.
