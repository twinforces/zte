# Official / auditor console

Hardware-key gated commands. Slice 3 lives at **`/official`** in [clients/web](../web/README.md) (same Vite app, different View). Actor seat stands in for PIV until tokens are wired.

What it can do: propose RegisterVoter / SoftDeleteVoter, list pending, EndorsePending, PublishRollCutoff, OfficialVoterRecord, PrecinctMirror.

What it must not do: hard-delete. There is no button.

API docs (from the YAML spec, always): FastAPI `/docs` and `/redoc`; static `docs/api/index.html` from `python3 scripts/generate_api_docs.py`.
