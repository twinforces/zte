# Registration service (slice 1)

**Why:** The roll is the highest-value target. Mutations must be pending until 3-of-5 co-signs. Public sees counts and name frequencies, not PII. Ordinary personal view is ACK-shaped status, not a ballot.

**How:** FastAPI `POST /commands/{name}` and `GET /queries/{name}`. DuckDB is the local working set (append-only facts; no hard-delete method). Uvicorn points `append_fact` at Fabric (`ZTE_LEDGER=fabric`, gateway `http://127.0.0.1:7474`). Harness tests keep the DuckDB fake. Bootstrap five seats for tests. Freeze cutoff is published data: post-cutoff facts still append, precinct mirror ignores them.

Official console: `http://127.0.0.1:5173/official` hub, then `/official/register` (VRI), `/official/create` (ERR), `/official/ballotdesign` (Ballot Definition format) (same Vite app). Query `ListPendingProposals` needs `X-ZTE-Actor-Key-Id`. GET queries and `/preview` send `Cache-Control: no-store` so the clerk console cannot keep an empty pending list after a propose. API docs: `/docs` on the service, generated HTML in `docs/api/`.

Fabric pin: **2.5.16** LTS ([infra/fabric/VERSION](../../infra/fabric/VERSION)). Thin driver: `fabric_ledger.py` (JSON invoke to a gateway; tests mock it). Native lab (no Docker): [infra/fabric/native](../../infra/fabric/native/). Live registration HTTP dual-writes facts to that gateway, then DuckDB `read_json`s a Fabric fact export at boot. MSP/TLS is Crypto Fairy (who/what/where), not the public jobs/paper story. Start the lab before uvicorn.

PIV: `EnrollHardwareKey` / `RevokeHardwareKey` / `GET /queries/HardwareKey`. Revoke is immediate, attributed, soft-delete. Last key for a seat still revokes (`last_key_for_seat`).

Passkey PLACEHOLDER: `BeginPasskeyChallenge`, `FinishPasskeyRegister`, `FinishPasskeyUnlock`. Binds `credential_id` to an enrolled seat. **Signatures are not verified.** Not PIV. Not voter login. `/official` shows the disclaimer list.

Election definition (**not** VRI): `DefineContest` / `DefineOption` / `AssignStyleContest` / `PublishBallotDefinition` / `IssueBallotSheet` / soft-delete; kinds `candidate_office`, `initiative`, `proposition`. Optional `write_in`. Layout hints (`break_before`, `keep_together`, `group`, `divider_after`) default on the contest and may override per precinct. **Government clerk** — one `gov` key, immediately live; other seats `gov_required`. Queries `ListContests`, `ListBallotStyles`, `BallotFacePreview`, `PublishedBallotDefinition`, `BallotIssuePublicKey`. Clerk raster `GET /preview/ballot.png` (actor header, `precinct_id`, `printed_code`, optional 1-based `page`) paints one letter face or stacks when `page` is omitted; the style page is cached and `U`/QR overlay on top. Hairline between contests. Minted `U` is random UUIDv4; issued QR is `{U}/p{page}.{sig}` (Ed25519 PLACEHOLDER, not PIV). UUID-shaped UUIDv7 is `timestamped_u`. YAML forest `GET /export/ballot-definition.yaml`. PNG and YAML are human artifacts, not CQRS commands. Write-in names are a later counting crop, not this service. Candidates are not voters. Roll mutations stay 3-of-5.

Unnamed `DefineOption` (blank name) and query `NextCloneName` pick a line from the Elasticsearch 2.x comic-book `names.txt` (demo clone labels, not legal ballot names). `/official` has a Clone name button. Blank initiative/proposition titles and query `NextMeasureLine` pick a public-domain Shakespeare or poem line. `/official` has a Poem line button. `arbitrary_test_ballot` builds mixed office-and-measure specs.

Print: `PrintIssuedSheet` / `ListPrinters` / `GET /preview/ballot.pdf`. Capture (eSCL, hopper) is a separate service. Canary envelope/claim/reveal live here; live image commitment is posted from capture `CommitImagePair`. Not this slice: real WebAuthn signature verify.

