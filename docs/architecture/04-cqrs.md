# 04 — CQRS (REST + JSON)

## Why

Commands change permissioned facts or enqueue physical-world jobs. Queries never do. Mixing them invites "GET that deletes a voter." A uniform `POST /commands/{name}` and `GET /queries/{name}` means every service, including red-team twins, is interchangeable behind [docs/contracts/openapi/zte-cqrs.yaml](../contracts/openapi/zte-cqrs.yaml).

## Rules

- JSON request and response bodies only. No XML, no SOAP, no multipart except documented image ingest that immediately becomes an object-store id (PNG bytes do not ride around as base64 in query responses). YAML forests author fixtures and ballot defs; ingest emits JSON. [20-yaml.md](20-yaml.md).
- Every command and query handler records Micrometer/Dropwizard-style metrics and an OpenTelemetry span.
- Idempotency keys on commands that might be retried (registration mutations, image commit).
- Time fields are UTC ISO-8601.
- Errors use the shared envelope in the OpenAPI file (`ZTE.Error`).
- Read models for the public may lag; the bulletin board says `as_of` on every aggregate.

## Command vs query ownership (sketch)

Commands (examples): `EnrollHardwareKey`, `RegisterVoter`, `SoftDeleteVoter`, `MintCanaryCoupons`, `RegisterCanaryIntent`, `RedeemCanaryCoupon`, `RevealCanary`, `CommitTestBallot`, `CommitImagePair`, `RecordImageSubstitution`, `PublishImages`, `RecordCounterReport`, `TriggerMulligan`, `SubmitObserverReport`.

Queries (examples): `PersonalStatus`, `PublicAggregates`, `LastNameFrequencies`, `ImageSet`, `CounterAgreement`, `CanaryPage`, `RLASample`.

Payload `$ref` NIST definitions where they exist; otherwise `zte-extensions.json`.
