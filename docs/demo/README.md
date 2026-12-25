# Demo gallery

Static screenshots of the web-only demo (`/` public board, `/official` clerk console) plus one issued 300 dpi letter and the **complete Swagger UI** for the CQRS YAML. Live: [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/) ([swagger.html](https://twinforces.github.io/zte/swagger.html)). Clickable walkthrough (canned queries, writes `alert("(this is just a demo)")`): [https://twinforces.github.io/zte/app/](https://twinforces.github.io/zte/app/). Local: [index.html](index.html), [swagger.html](swagger.html), [app/](app/). NIST type pages: [nist/index.html](nist/index.html). Lane County 2026 paper is nested under [lane/index.html](lane/index.html) by place, then party — not one page of every letter face. Implementation dive (timeline + cost lists): [implementation.html](implementation.html). Rules and philosophy live on [zero-trust-elections.grok.me](https://zero-trust-elections.grok.me); do not keep a second copy of this gallery there. These files are not a hosted election. GitHub Pages publishes this folder, copies `zte-cqrs.yaml` to `/openapi/`, copies Redoc to `/api/`, and the extensions schema at `/schema/` from `.github/workflows/pages.yml`. Rebuild the walkthrough with `./scripts/build_static_demo.sh` (Vite `base` `/zte/app/`, committed under `docs/demo/app/`).

Kitchen-table ten-ballot (print, mark, scan, shuffle, scan wrong-way): [TEN_BALLOT.md](TEN_BALLOT.md).

## Recapture

```
# terminal 1
export ZTE_LEDGER=duckdb ZTE_DUCKDB=':memory:' ZTE_ORACLE=demo
python3 -m uvicorn app:app --app-dir services/registration --host 127.0.0.1 --port 8000

# terminal 2
cd clients/web && npm run dev -- --host 127.0.0.1 --port 5173

# seed the live API, then screenshots of /official without ?lab=1
python3 scripts/seed_lane_election.py --live
```

`python3 scripts/virtual_election.py --demo-shots` writes a few filled comic-book faces (`marked-iron-man-dunes-p1.png`, …) next to the empty Lane stills.

`seed_lane_election.py --live` writes one PNG per letter face (`lane-dunes-p1.png`, …) plus `seed-lane.json` (comic-book voters, nationwide IRS 990 addresses, one pending RegisterVoter for the inbox). `seed_demo.py` is the older Hopper/Mayor kitchen-sink. Clerk stills are taken against Vite on 5173 **without** `?lab=1` (lectures and PLACEHOLDER walls are implementer-only). iOS Simulator stills: `./scripts/ios_screenshots.sh` → `shots/ios-public-board.png`, `ios-ack.png`, and `ios-canary.png`. No App Store. Kotlin is not in this gallery.
