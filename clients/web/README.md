# Web client

**Why M-V-VM:** election rules do not live in Tailwind. The ViewModel (`src/viewmodels/personalStatus.js`, Python twin in `services/personal-view/viewmodel.py`) refuses PII on the ACK screen.

Ordinary view: **You voted. We got it.** Public `/` shows aggregates and last-name / first-name frequencies. No marks, no `E`/`U`/checksum. Architecture lectures, API docs, and the passkey PLACEHOLDER wall stay behind `?lab=1`.

```
# terminal 1
pip install -r requirements.txt
uvicorn app:app --app-dir services/registration

# terminal 2
cd clients/web && npm install && npm run dev
```

`/official` is the clerk hub. Tiles follow `CommandMatrix` cells (`deskAccess.js`); a `refuse` cell is not a desk, and capture desks stay officialdom. Every desk paints TA3.2-E `SignedHashValidation` hex (Don't Know if a counter binary is missing). `/official/checklists` is the five-phase list (pre-election, L&A, poll worker, election night, retain/remove) plus a county overlay picker. `/official/cure` is envelope signature review and the 21-day cure (capture service). `/official/marks` is the two-party mark station (overvote / undervote / unreadable / non-vote), close-contest gallery, and L&A hashes. `/official/proofing` is ten named Ballot Definition checks. `/official/register` is the VRI roll desk (name, address, ids, classifications, request; precinct picker; find voter; pending add/remove until EndorsementPolicy m of n; cutoff/mirror; one Propose correction that is remove plus add, not `UpdateVoter`). `/official/create` queues ERR contests, parties, units, and options then `SubmitElectionDefinition` (one transactional POST). `/official/schema` is search / inspect / edit for every catalog object (`SchemaBrowser`; leaf Define*; inspect-only `ElectionEventLog`). `/official/ballotdesign` is BallotFormat plus the 300 dpi face (`GET /preview/ballot.png`), symbols, publish, and issue. YAML forest downloads from `/export/ballot-definition.yaml`. JSON shop package from `/export/ballot-definition.json`. `/docs` proxies to FastAPI Swagger built from `zte-cqrs.yaml`. Vite proxies `/preview` and `/export` to the registration service.

Clerk glass uses **[grumpy-react](https://github.com/twinforces/grumpy-react)**: KVC fields, UIType validation, TTL query cache, DataTable, RelationPopup. Sibling install: `file:../../../grumpy-react`. `python3 scripts/gen_web_models.py` overwrites `src/kvc/generatedModels.js` (names and types only). Clerk labels and help stay in `clerkModels.js` (generation gap). KvcField shows help, info, and validation errors. Create desk to-one pointers (election district, precinct style, contest, party) open a catalog overlay and write the id.

`npm test` runs the ViewModel and clerk-model node tests. Generic key-path / table tests live in grumpy-react. Python harness also covers the same ViewModel vectors.

Captured stills of these surfaces: [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/) ([docs/demo/](../../docs/demo/)).
