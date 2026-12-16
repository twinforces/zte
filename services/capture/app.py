"""Capture CQRS HTTP: images only. No scanner totals. No XML on this wire."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse, Response

_HERE = Path(__file__).resolve().parent
_BALLOT = _HERE.parent / "ballot-production"
for p in (_HERE, _BALLOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from escl import EsclImagingDriver
from hopper import LabHopperImagingDriver, utc_now
from object_store import MemoryObjectStore, sha256_hex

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


def create_app(
    *,
    hopper: LabHopperImagingDriver | None = None,
    escl: EsclImagingDriver | None = None,
    store: MemoryObjectStore | None = None,
) -> FastAPI:
    store = store or MemoryObjectStore()
    hopper = hopper or LabHopperImagingDriver(store=store)
    app = FastAPI(title="ZTE capture")
    app.state.store = store
    app.state.hopper = hopper
    app.state.escl = escl
    app.state.captures: list[dict] = []

    def _openapi() -> dict:
        return yaml.safe_load(SPEC_PATH.read_text())

    app.openapi = _openapi

    @app.get("/health")
    def health() -> dict:
        imaging = "escl" if escl is not None else "lab-hopper"
        return {
            "ok": True,
            "imaging": imaging,
            "hopper_remaining": hopper.remaining(),
            "captures": len(app.state.captures),
        }

    @app.put("/objects")
    async def put_object(request: Request) -> dict:
        raw = await request.body()
        if not raw.startswith(b"\x89PNG"):
            return _err("not_png", "object store ingest is PNG", 400)
        digest = store.put(raw)
        return {"object_store_id": digest, "png_sha256": digest}

    @app.get("/objects/{sha}")
    def get_object(sha: str) -> Response:
        try:
            data = store.get(sha)
        except KeyError:
            return _err("missing_object", sha, 404)
        return Response(content=data, media_type="image/png")

    @app.post("/commands/{name}")
    def post_command(name: str, payload: dict[str, Any]) -> Any:
        if name in HARD_DELETE_NAMES:
            return _err(
                "hard_delete_forbidden",
                "Hard erase is a bug. Soft-delete only.",
                400,
            )
        body = payload.get("body") or {}
        if name == "ShuffleLabHopper":
            seed = (body.get("seed") or "").strip()
            if not seed:
                return _err("missing_seed", "body.seed required", 400)
            pages = body.get("png_sha256s")
            if pages:
                blobs = []
                for digest in pages:
                    try:
                        blobs.append(store.get(digest))
                    except KeyError:
                        return _err("missing_object", digest, 404)
                hopper.load(blobs)
            order = hopper.shuffle(seed)
            return {
                "accepted": True,
                "status": "accepted",
                "seed": seed,
                "order": order,
                "count": len(order),
            }
        if name == "LoadLabHopper":
            digests = body.get("png_sha256s") or []
            blobs = []
            for digest in digests:
                try:
                    blobs.append(store.get(digest))
                except KeyError:
                    return _err("missing_object", digest, 404)
            hopper.load(blobs)
            return {"accepted": True, "status": "accepted", "count": len(blobs)}
        if name == "ScanNext":
            role = body.get("scanner_role") or "a"
            source = (body.get("source") or "lab").strip()
            hopper.scanner_role = role
            if source == "escl":
                if escl is None:
                    return _err("no_escl", "ZTE_ESCL_URL not set", 409)
                escl.scanner_role = role
                cap = escl.emit_image()
            else:
                cap = hopper.emit_image()
                if cap is None:
                    return _err("hopper_empty", "lab hopper is empty", 409)
            if "total" in cap or "cvr" in cap or "contest" in str(cap).lower():
                return _err("scanner_totals_forbidden", "images only", 400)
            app.state.captures.append(cap)
            return {"accepted": True, "status": "accepted", "body": cap}
        if name == "RecordImageCapture":
            digest = body.get("png_sha256")
            if not digest:
                return _err("missing_png", "body.png_sha256 required", 400)
            try:
                png = store.get(digest)
            except KeyError:
                return _err("missing_object", digest, 404)
            if sha256_hex(png) != digest:
                return _err("hash_mismatch", "bytes do not match png_sha256", 409)
            cap = {
                "@type": "ZTE.ImageCapture",
                "device_id": body.get("device_id") or "manual",
                "captured_at": body.get("captured_at") or utc_now(),
                "png_sha256": digest,
                "object_store_id": digest,
                "content_type": "image/png",
                "pair_id": body.get("pair_id") or "manual",
                "scanner_role": body.get("scanner_role") or "a",
            }
            app.state.captures.append(cap)
            return {"accepted": True, "status": "accepted", "body": cap}
        return _err("unknown_command", f"no handler for {name}", 404)

    @app.get("/queries/{name}")
    def get_query(
        name: str,
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        del x_zte_actor_key_id
        if name == "ListCaptures":
            return {
                "body": {
                    "@type": "ZTE.CaptureList",
                    "captures": list(app.state.captures),
                }
            }
        if name == "ScannerCapabilities":
            if escl is None:
                return {
                    "body": {
                        "@type": "ZTE.ScannerCapabilities",
                        "device_id": hopper.device_id,
                        "make_and_model": "lab-hopper",
                        "document_formats": ["image/png"],
                        "input_sources": ["Lab"],
                        "x_resolutions": [300],
                        "has_totals": False,
                    }
                }
            return {"body": escl.capabilities()}
        return _err("unknown_query", f"no handler for {name}", 404)

    return app


def runtime_app() -> FastAPI:
    url = os.environ.get("ZTE_ESCL_URL", "").strip()
    escl = EsclImagingDriver(url) if url else None
    return create_app(escl=escl)


app = runtime_app()
