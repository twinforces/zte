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

from commitment_note import NoteFn, apply_note, from_env
_OBS = Path(__file__).resolve().parents[1] / "observability"
if str(_OBS) not in sys.path:
    sys.path.insert(0, str(_OBS))
from observability import from_env as obs_from_env
from escl import EsclImagingDriver
from hopper import LabHopperImagingDriver, utc_now
from object_store import MemoryObjectStore, sha256_hex
from layout import scrub_from_wire
from qr_auth import bad_sheet_signature, duplicate_sheet_event
from qr_read import read_printed_code
from stray import detect_stray
from wire_read import DEFAULT_FILL, png_to_wire, wires_agree

SPEC_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "contracts" / "openapi" / "zte-cqrs.yaml"
)
HARD_DELETE_NAMES = {
    "HardDelete",
    "HardDeleteVoter",
    "PurgeVoter",
    "EraseVoter",
}


def try_commit_pair(
    store: MemoryObjectStore,
    commitments: list,
    disagreements: list,
    strays: list | None = None,
    duplicates: list | None = None,
    bad_sigs: list | None = None,
    substitutions: list | None = None,
    *,
    sha_a: str,
    sha_b: str,
    book: dict,
    vote_for: dict | None = None,
    threshold: float = DEFAULT_FILL,
    pair_id: str | None = None,
    issue_public_key_hex: str | None = None,
) -> dict:
    """Match two PNGs by QR U, then by vote boxes. Order of the stack does not matter."""
    png_a = store.get(sha_a)
    png_b = store.get(sha_b)
    ua = read_printed_code(png_a, book)
    ub = read_printed_code(png_b, book)
    pair_id = pair_id or ua
    if ua != ub:
        rec = {
            "@type": "ZTE.ScanDisagreement",
            "pair_id": pair_id,
            "png_sha256_a": sha_a,
            "png_sha256_b": sha_b,
            "detected_at": utc_now(),
        }
        disagreements.append(rec)
        return {"ok": False, "code": "dual_scan_mismatch", "body": rec}
    wire_a = png_to_wire(
        png_a, book, printed_code=ua, vote_for=vote_for or {}, mark_fill_threshold=threshold
    )
    wire_b = png_to_wire(
        png_b, book, printed_code=ua, vote_for=vote_for or {}, mark_fill_threshold=threshold
    )
    if not wires_agree(wire_a, wire_b):
        rec = {
            "@type": "ZTE.ScanDisagreement",
            "pair_id": pair_id,
            "png_sha256_a": sha_a,
            "png_sha256_b": sha_b,
            "wire_a": wire_a,
            "wire_b": wire_b,
            "detected_at": utc_now(),
        }
        disagreements.append(rec)
        return {"ok": False, "code": "dual_scan_mismatch", "body": rec}
    dup = duplicate_sheet_event(commitments, ua, png_sha256=sha_a)
    found_dup = []
    if dup:
        found_dup.append(dup)
        if duplicates is not None:
            duplicates.append(dup)
    found_sig = []
    for sha, png in ((sha_a, png_a), (sha_b, png_b)):
        ev = bad_sheet_signature(
            png, book, issue_public_key_hex, png_sha256=sha
        )
        if ev:
            found_sig.append(ev)
            if bad_sigs is not None:
                bad_sigs.append(ev)
    commit = {
        "@type": "ZTE.ImageCommitment",
        "png_sha256": sha_a,
        "png_sha256_b": sha_b,
        "pair_id": pair_id,
        "committed_at": utc_now(),
        "wire": wire_a,
    }
    commitments.append(commit)
    found = []
    for sha, png in ((sha_a, png_a), (sha_b, png_b)):
        ev = detect_stray(png, book, ua, png_sha256=sha)
        if ev:
            found.append(ev)
            if strays is not None:
                strays.append(ev)
    original_sha = found[0]["png_sha256"] if found else sha_a
    cleaned, sub = scrub_from_wire(
        book, wire_a, original_png_sha256=original_sha, substituted_at=utc_now()
    )
    store.put(cleaned)
    if found:
        sub["note"] = (
            "Original is never deleted; public sees cleaned only. "
            "Stray ink stayed on the camera PNG."
        )
    if substitutions is not None:
        substitutions.append(sub)
    return {
        "ok": True,
        "body": commit,
        "stray_marks": found,
        "duplicate_sheets": found_dup,
        "bad_signatures": found_sig,
        "substitution": sub,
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
    note_commitment: NoteFn | None = None,
    observability: Any | None = None,
) -> FastAPI:
    store = store or MemoryObjectStore()
    hopper = hopper or LabHopperImagingDriver(store=store)
    if escl is not None:
        escl.store = store
    if note_commitment is None:
        note_commitment = from_env()
    obs = observability if observability is not None else obs_from_env()
    app = FastAPI(title="ZTE capture")
    app.state.store = store
    app.state.hopper = hopper
    app.state.escl = escl
    app.state.note_commitment = note_commitment
    app.state.observability = obs
    app.state.captures: list[dict] = []
    app.state.commitments: list[dict] = []
    app.state.disagreements: list[dict] = []
    app.state.strays: list[dict] = []
    app.state.duplicates: list[dict] = []
    app.state.bad_sigs: list[dict] = []
    app.state.substitutions: list[dict] = []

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
            "commitments": len(app.state.commitments),
            "observability": type(obs).__name__,
        }

    @app.middleware("http")
    async def observe_http(request, call_next):
        path = request.url.path
        obs.count("zte.http", 1, method=request.method, path=path)
        with obs.span("zte.http", method=request.method, path=path):
            return await call_next(request)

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
                try:
                    cap = escl.emit_image()
                except Exception as e:
                    return _err("escl_failed", str(e), 409)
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
        if name == "CommitImagePair":
            sha_a = body.get("png_sha256_a")
            sha_b = body.get("png_sha256_b")
            book = body.get("book")
            if not sha_a or not sha_b:
                return _err("missing_png", "body.png_sha256_a and png_sha256_b required", 400)
            if not isinstance(book, dict) or not (book.get("faces") or []):
                return _err("missing_book", "body.book (ZTE.BallotBook) required", 400)
            knobs = body.get("knobs") or {}
            threshold = float(knobs.get("mark_fill_threshold") or DEFAULT_FILL)
            pub = body.get("issue_public_key_hex")
            try:
                out = try_commit_pair(
                    store,
                    app.state.commitments,
                    app.state.disagreements,
                    app.state.strays,
                    app.state.duplicates,
                    app.state.bad_sigs,
                    app.state.substitutions,
                    sha_a=sha_a,
                    sha_b=sha_b,
                    book=book,
                    vote_for=body.get("vote_for") or {},
                    threshold=threshold,
                    pair_id=body.get("pair_id"),
                    issue_public_key_hex=pub,
                )
            except KeyError as e:
                return _err("missing_object", str(e), 404)
            except ValueError as e:
                return _err("wire_read_failed", str(e), 400)
            if not out["ok"]:
                return JSONResponse(
                    status_code=409,
                    content={
                        "@type": "ZTE.Error",
                        "code": out["code"],
                        "message": "cameras disagree",
                        "body": out["body"],
                    },
                )
            apply_note(app.state.note_commitment, out)
            return {
                "accepted": True,
                "status": "accepted",
                "body": out["body"],
                "stray_marks": out.get("stray_marks") or [],
                "duplicate_sheets": out.get("duplicate_sheets") or [],
                "bad_signatures": out.get("bad_signatures") or [],
                "substitution": out.get("substitution"),
                "commitment_note": out.get("commitment_note"),
            }
        if name == "PairScanPasses":
            book = body.get("book")
            a_list = body.get("png_sha256s_a") or []
            b_list = body.get("png_sha256s_b") or []
            if not isinstance(book, dict) or not (book.get("faces") or []):
                return _err("missing_book", "body.book (ZTE.BallotBook) required", 400)
            if not a_list or not b_list:
                return _err("missing_png", "body.png_sha256s_a and png_sha256s_b required", 400)
            knobs = body.get("knobs") or {}
            threshold = float(knobs.get("mark_fill_threshold") or DEFAULT_FILL)
            vote_for = body.get("vote_for") or {}
            pub = body.get("issue_public_key_hex")
            by_u: dict[str, str] = {}
            try:
                for sha in b_list:
                    u = read_printed_code(store.get(sha), book)
                    if u in by_u:
                        ev = duplicate_sheet_event(
                            [{"pair_id": u}], u, png_sha256=sha
                        )
                        if ev:
                            app.state.duplicates.append(ev)
                    by_u[u] = sha
            except (KeyError, ValueError) as e:
                return _err("pass_b_unreadable", str(e), 400)
            committed = []
            unmatched_a = []
            seen_a: set[str] = set()
            for sha in a_list:
                try:
                    u = read_printed_code(store.get(sha), book)
                except (KeyError, ValueError) as e:
                    return _err("pass_a_unreadable", str(e), 400)
                if u in seen_a:
                    ev = duplicate_sheet_event(
                        [{"pair_id": u}], u, png_sha256=sha
                    )
                    if ev:
                        app.state.duplicates.append(ev)
                    unmatched_a.append(u)
                    continue
                seen_a.add(u)
                sha_b = by_u.pop(u, None)
                if not sha_b:
                    unmatched_a.append(u)
                    continue
                out = try_commit_pair(
                    store,
                    app.state.commitments,
                    app.state.disagreements,
                    app.state.strays,
                    app.state.duplicates,
                    app.state.bad_sigs,
                    app.state.substitutions,
                    sha_a=sha,
                    sha_b=sha_b,
                    book=book,
                    vote_for=vote_for,
                    threshold=threshold,
                    pair_id=u,
                    issue_public_key_hex=pub,
                )
                apply_note(app.state.note_commitment, out)
                committed.append(out)
            return {
                "accepted": True,
                "status": "accepted",
                "pairs": committed,
                "unmatched_a": unmatched_a,
                "unmatched_b": list(by_u.keys()),
            }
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
        if name == "ImageSet":
            return {
                "body": {
                    "@type": "ZTE.ImageSet",
                    "commitments": list(app.state.commitments),
                    "disagreements": list(app.state.disagreements),
                    "stray_marks": list(app.state.strays),
                    "duplicate_sheets": list(app.state.duplicates),
                    "bad_signatures": list(app.state.bad_sigs),
                    "substitutions": list(app.state.substitutions),
                }
            }
        return _err("unknown_query", f"no handler for {name}", 404)

    return app


def runtime_app() -> FastAPI:
    url = os.environ.get("ZTE_ESCL_URL", "").strip()
    store = MemoryObjectStore()
    escl = EsclImagingDriver(url, store=store) if url else None
    return create_app(escl=escl, store=store)


app = runtime_app()
