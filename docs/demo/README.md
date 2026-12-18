# Demo gallery

Static screenshots of the web-only demo (`/` public board, `/official` clerk console, OpenAPI `/docs`) plus one issued 300 dpi letter. Live: [https://twinforces.github.io/zte/](https://twinforces.github.io/zte/). Local: [index.html](index.html). Implementation dive (timeline + cost lists): [implementation.html](implementation.html). Paste-ready grok.me section: [grok-me-implementation.md](grok-me-implementation.md). These files are not a hosted election. GitHub Pages publishes this folder (and the extensions schema at `/schema/`) from `.github/workflows/pages.yml`.

Kitchen-table ten-ballot (print, mark, scan, shuffle, scan wrong-way): [TEN_BALLOT.md](TEN_BALLOT.md).

## Recapture

```
# terminal 1
python3 -m uvicorn app:app --app-dir services/registration --host 127.0.0.1 --port 8000

# terminal 2
cd clients/web && npm run dev -- --host 127.0.0.1 --port 5173

# seed then screenshots
python3 scripts/seed_demo.py
```

`seed_demo.py` writes `seed.json` (demo record ids) and `shots/ballot-sheet.png`. `seed_lane_election.py` writes one PNG per letter face (`lane-dunes-p1.png`, …) plus `seed-lane.json` (one comic-book voter per two-word catalog name, nationwide IRS 990 addresses, felon and PO-box oracles). Clerk stills are taken against Vite on 5173 **without** `?lab=1` (lectures and PLACEHOLDER walls are implementer-only). iOS Simulator stills: `./scripts/ios_screenshots.sh` → `shots/ios-public-board.png`, `ios-ack.png`, and `ios-canary.png`. No App Store. Kotlin is not in this gallery.
