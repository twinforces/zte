# Web client

**Why M-V-VM:** election rules do not live in Tailwind. The ViewModel (`src/viewmodels/personalStatus.js`, Python twin in `services/personal-view/viewmodel.py`) refuses PII on the ACK screen.

Ordinary view: **You voted. We got it.** Public `/` shows aggregates and last-name / first-name frequencies. No marks, no `E`/`U`/checksum.

```
# terminal 1
pip install -r requirements.txt
uvicorn app:app --app-dir services/registration

# terminal 2
cd clients/web && npm install && npm run dev
```

`npm test` runs the ViewModel node tests. Python harness also covers the same vectors.
