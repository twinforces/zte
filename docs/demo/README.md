# Demo gallery

Static screenshots of the web-only demo (`/` public board, `/official` clerk console, OpenAPI `/docs`) plus one issued 300 dpi letter. Open [index.html](index.html) in a browser. These files are not a hosted election.

## Recapture

```
# terminal 1
python3 -m uvicorn app:app --app-dir services/registration --host 127.0.0.1 --port 8000

# terminal 2
cd clients/web && npm run dev -- --host 127.0.0.1 --port 5173

# seed then screenshots
python3 scripts/seed_demo.py
```

`seed_demo.py` writes `seed.json` (demo record ids) and `shots/ballot-sheet.png`. Clerk stills are taken against Vite on 5173. Native phone apps are not in this gallery.
