"""Audit CQRS HTTP: observer intake. Not a tally. Not a veto.

Full narrative stays permissioned. The bulletin gets counts only.
Do not invent a second observer-body type. No XML.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse

_HERE = Path(__file__).resolve().parent
_REG = _HERE.parent / "registration"
_OBS = _HERE.parent / "observability"
_BB = _HERE.parent / "bulletin-board"
for p in (_HERE, _REG, _OBS, _BB):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from board import MemoryBulletinBoard
from observability import from_env as obs_from_env
from observer import observer_report, public_index, utc_now

SPEC_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "contracts" / "openapi" / "zte-cqrs.yaml"
)
HARD_DELETE_NAMES = {
    "HardDelete",
    "HardDeleteVoter",
    "PurgeVoter",
    "EraseVoter",
}


def _err(code: str, message: str, status: int) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"@type": "ZTE.Error", "code": code, "message": message},
    )


def create_app(*, observability: Any | None = None, bulletin: Any | None = None) -> FastAPI:
    obs = observability if observability is not None else obs_from_env()
    board = bulletin if bulletin is not None else MemoryBulletinBoard()
    app = FastAPI(title="ZTE audit")
    app.state.observability = obs
    app.state.bulletin = board
    app.state.reports: list[dict] = []

    def _openapi() -> dict:
        return yaml.safe_load(SPEC_PATH.read_text())

    app.openapi = _openapi

    @app.get("/health")
    def health() -> dict:
        return {
            "ok": True,
            "service": "audit",
            "reports": len(app.state.reports),
            "observability": type(obs).__name__,
            "bulletin": type(board).__name__,
        }

    @app.middleware("http")
    async def observe_http(request: Request, call_next):
        path = request.url.path
        ctype = (request.headers.get("content-type") or "").lower()
        if "xml" in ctype:
            return _err("xml_forbidden", "CQRS is JSON. No XML on this wire.", 400)
        obs.count("zte.http", 1, method=request.method, path=path)
        with obs.span("zte.http", method=request.method, path=path):
            response = await call_next(request)
        if request.method == "GET":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/commands/{name}")
    def post_command(name: str, payload: dict[str, Any]) -> Any:
        if name in HARD_DELETE_NAMES:
            return _err(
                "hard_delete_forbidden",
                "Hard erase is a bug. Soft-delete only.",
                400,
            )
        body = payload.get("body") or {}
        if name == "SubmitObserverReport":
            precinct = (body.get("precinct_id") or "").strip()
            party = (body.get("party_id") or "").strip()
            text = (body.get("text") or "").strip()
            if not precinct or not party or not text:
                return _err(
                    "missing_field",
                    "body.precinct_id, party_id, and text required",
                    400,
                )
            rec = observer_report(
                precinct_id=precinct,
                party_id=party,
                text=text,
                category=(body.get("category") or "").strip() or None,
                submitted_at=body.get("submitted_at") or utc_now(),
            )
            app.state.reports.append(rec)
            index = public_index(app.state.reports, as_of=rec["submitted_at"])
            board.publish(index)
            return {"accepted": True, "status": "accepted", "body": rec}
        return _err("unknown_command", f"no handler for {name}", 404)

    @app.get("/queries/{name}")
    def get_query(
        name: str,
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        del x_zte_actor_key_id
        return _err("unknown_query", f"no handler for {name}", 404)

    return app


def runtime_app() -> FastAPI:
    return create_app()


app = runtime_app()
