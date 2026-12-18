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

`/official` is the registration admin console (3-of-5 on the roll, soft-delete, cutoff, official lookup) and the ballot-definition loop: government-clerk contest/option admin plus the live 300 dpi face (`GET /preview/ballot.png`). Publish definition snapshots the style; YAML forest downloads from `/export/ballot-definition.yaml`. `/docs` proxies to FastAPI Swagger built from `zte-cqrs.yaml`. Vite proxies `/preview` and `/export` to the registration service.

`npm test` runs the ViewModel node tests. Python harness also covers the same vectors.

Captured stills of these surfaces: [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/) ([docs/demo/](../../docs/demo/)).
