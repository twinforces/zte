"""Capture CQRS HTTP original prototype: images only.

Load-bearing HTTP is Go and Rust. This FastAPI file is the pytest host.
No scanner totals. No XML on this wire.
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, Header, Query, Request
from fastapi.responses import JSONResponse, Response

_HERE = Path(__file__).resolve().parent
_BALLOT = _HERE.parent / "ballot-production"
for p in (_HERE, _BALLOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from close import (
    UNCOUNTABLE_REASONS,
    VOID_REASONS,
    close_json,
    live_precinct_u,
    precinct_close,
    sheet_channel,
)
from join_throttle import JoinThrottle, find_issued
from envelope_review import (
    accept_after_cure,
    apply_review,
    cure_policy,
    empty_envelope,
    envelope_accepted,
    record_cure,
    record_notice,
)
from commitment_note import NoteFn, apply_note, from_env
from publish import published_image_set, substitution_for
_OBS = Path(__file__).resolve().parents[1] / "observability"
if str(_OBS) not in sys.path:
    sys.path.insert(0, str(_OBS))
from gelf import from_env as log_from_env
from observability import from_env as obs_from_env, observe_http
_NOTIFY = Path(__file__).resolve().parents[1] / "notification"
if str(_NOTIFY) not in sys.path:
    sys.path.insert(0, str(_NOTIFY))
from notify import NullNotificationDriver, observe_notify
_BUS = Path(__file__).resolve().parents[1] / "bus"
if str(_BUS) not in sys.path:
    sys.path.insert(0, str(_BUS))
from bus import NullBusDriver, fanout, from_env as bus_from_env, observe_bus
_BB = Path(__file__).resolve().parents[1] / "bulletin-board"
if str(_BB) not in sys.path:
    sys.path.insert(0, str(_BB))
from board import MemoryBulletinBoard, observe_board
from escl import EsclImagingDriver
from hopper import LabHopperImagingDriver, observe_imaging, utc_now
from inventory import card_inventory, logic_and_accuracy, stamp_inventory
from twain import TwainDirectImagingDriver
from ipp_scan import IppScanImagingDriver
from object_store import MemoryObjectStore, observe_store, sha256_hex
from orient import canonicalize_then_strip
from qr_auth import bad_sheet_signature, duplicate_sheet_event
from qr_read import read_printed_code
from stray import detect_stray
from wire_read import DEFAULT_FILL, png_to_wire, wires_agree
from ballot_review import (
    adjudication_log,
    apply_interpretation,
    close_contest_gallery,
    empty_review,
    marginal_mark_queue,
    option_fills,
    option_rows,
    original_marks_from_wire,
    record_contact,
    store_oriented,
    vote_for_map,
    vote_variation_map,
)

SPEC_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "contracts" / "openapi" / "zte-cqrs.yaml"
)
HARD_DELETE_NAMES = {
    "HardDelete",
    "HardDeleteVoter",
    "PurgeVoter",
    "EraseVoter",
}


def _official_alert(notify: Any, kind: str) -> None:
    try:
        notify.send(
            "official",
            {"@type": "ZTE.OfficialAlert", "kind": kind, "at": utc_now()},
        )
    except Exception:
        return


def _remember_review(
    reviews: dict | None,
    store: MemoryObjectStore,
    png: bytes,
    book: dict,
    printed: str,
    camera_sha: str,
    original_marks: list | None = None,
    vote_for: dict | None = None,
    threshold: float = DEFAULT_FILL,
) -> None:
    if reviews is None or not printed:
        return
    prior = reviews.get(printed) or {}
    oriented = store_oriented(store, png, book)
    rec = empty_review(
        printed_code=printed,
        oriented_png_sha256=oriented,
        camera_png_sha256=camera_sha,
        options=option_rows(book),
        fills=option_fills(png, book),
        mark_fill_threshold=float(
            prior.get("mark_fill_threshold") or threshold or DEFAULT_FILL
        ),
        original_marks=list(prior.get("original_marks") or original_marks or []),
        vote_for=prior.get("vote_for") or vote_for_map(book, vote_for),
        vote_variation=prior.get("vote_variation") or vote_variation_map(book),
    )
    rec["interpretations"] = list(prior.get("interpretations") or [])
    rec["contacts"] = list(prior.get("contacts") or [])
    rec["status"] = prior.get("status") or rec["status"]
    rec["changed_bits"] = list(prior.get("changed_bits") or [])
    rec["disagreement"] = prior.get("disagreement")
    reviews[printed] = rec


def try_commit_pair(
    store: MemoryObjectStore,
    commitments: list,
    disagreements: list,
    reviews: dict | None = None,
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
    container_id: str | None = None,
    device_id: str | None = None,
    scan_pass: str | None = None,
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
        _remember_review(
            reviews,
            store,
            png_a,
            book,
            pair_id,
            sha_a,
            vote_for=vote_for,
            threshold=threshold,
        )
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
        _remember_review(
            reviews,
            store,
            png_a,
            book,
            ua,
            sha_a,
            vote_for=vote_for,
            threshold=threshold,
        )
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
    stamp_inventory(
        commit,
        container_id=container_id,
        device_id=device_id,
        scan_pass=scan_pass,
    )
    commitments.append(commit)
    _remember_review(
        reviews,
        store,
        png_a,
        book,
        ua,
        sha_a,
        original_marks=original_marks_from_wire(wire_a),
        vote_for=vote_for,
        threshold=threshold,
    )
    found = []
    for sha, png in ((sha_a, png_a), (sha_b, png_b)):
        ev = detect_stray(png, book, ua, png_sha256=sha)
        if ev:
            found.append(ev)
            if strays is not None:
                strays.append(ev)
    original_sha = sha_a
    stripped = canonicalize_then_strip(png_a, book)
    cleaned_sha = store.put(stripped)
    sub = {
        "@type": "ZTE.ImageSubstitution",
        "original_png_sha256": original_sha,
        "cleaned_png_sha256": cleaned_sha,
        "substituted_at": utc_now(),
        "ballot_id": ua,
        "wire_id": wire_a.get("id"),
        "ballot_style_id": book.get("ballot_style_id"),
        "note": (
            "Dual-scan is a gate. Public raster is oriented camera, "
            "overlay stripped. Counters emit WireBallot."
        ),
    }
    if found:
        sub["note"] = (
            "Dual-scan is a gate. Public raster is oriented camera, "
            "overlay stripped. Stray ink stayed on the camera PNG."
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
    twain: TwainDirectImagingDriver | None = None,
    ipp: IppScanImagingDriver | None = None,
    store: MemoryObjectStore | None = None,
    note_commitment: NoteFn | None = None,
    observability: Any | None = None,
    bulletin: Any | None = None,
    log: Any | None = None,
    notification_driver: Any | None = None,
    bus_driver: Any | None = None,
) -> FastAPI:
    obs = observability if observability is not None else obs_from_env()
    logsink = log if log is not None else log_from_env()
    store = store or MemoryObjectStore()
    store = observe_store(store, obs)
    hopper = hopper or LabHopperImagingDriver(store=store)
    hopper = observe_imaging(hopper, obs)
    if escl is not None:
        escl.store = store
        escl = observe_imaging(escl, obs)
    if twain is not None:
        twain.store = store
        twain = observe_imaging(twain, obs)
    if ipp is not None:
        ipp.store = store
        ipp = observe_imaging(ipp, obs)
    if note_commitment is None:
        note_commitment = from_env()
    board = bulletin if bulletin is not None else MemoryBulletinBoard()
    board = observe_board(board, obs)
    notify = notification_driver or NullNotificationDriver()
    notify = observe_notify(notify, obs)
    bus = bus_driver or NullBusDriver()
    bus = observe_bus(bus, obs)
    app = FastAPI(title="ZTE capture")
    app.state.store = store
    app.state.hopper = hopper
    app.state.escl = escl
    app.state.twain = twain
    app.state.ipp = ipp
    app.state.note_commitment = note_commitment
    app.state.observability = obs
    app.state.log = logsink
    app.state.bulletin = board
    app.state.notification = notify
    app.state.bus = bus
    app.state.captures: list[dict] = []
    app.state.commitments: list[dict] = []
    app.state.disagreements: list[dict] = []
    app.state.strays: list[dict] = []
    app.state.duplicates: list[dict] = []
    app.state.bad_sigs: list[dict] = []
    app.state.substitutions: list[dict] = []
    app.state.check_ins: list[str] = []
    app.state.issued: list[dict] = []
    app.state.walkaways: list[str] = []
    app.state.voids: list[dict] = []
    app.state.provisionals: list[str] = []
    app.state.mail_counted: list[str] = []
    app.state.envelopes: dict[str, dict] = {}
    app.state.uncountables: list[dict] = []
    app.state.reviews: dict[str, dict] = {}
    app.state.reconciliations: list[dict] = []
    app.state.unused_stock: int = 0
    app.state.published_cleaned: set[str] = set()
    app.state.published_sets: dict[str, dict] = {}
    app.state.join_throttle = JoinThrottle()
    app.state.join_events: list[dict] = []

    def _openapi() -> dict:
        return yaml.safe_load(SPEC_PATH.read_text())

    app.openapi = _openapi

    @app.get("/health")
    def health() -> dict:
        if escl is not None:
            imaging = "escl"
        elif twain is not None:
            imaging = "twain"
        elif ipp is not None:
            imaging = "ipp"
        else:
            imaging = "lab-hopper"
        return {
            "ok": True,
            "imaging": imaging,
            "hopper_remaining": hopper.remaining(),
            "captures": len(app.state.captures),
            "commitments": len(app.state.commitments),
            "observability": type(obs).__name__,
            "bulletin": type(board).__name__,
            "notification": type(getattr(notify, "inner", notify)).__name__,
            "bus": type(getattr(bus, "inner", bus)).__name__,
        }

    @app.middleware("http")
    async def observe_cqrs(request, call_next):
        response = await observe_http(obs, request, call_next, log=logsink)
        if request.method == "GET":
            response.headers["Cache-Control"] = "no-store"
        return response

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

    @app.get("/public/objects/{sha}")
    def get_public_object(sha: str) -> Response:
        if sha not in app.state.published_cleaned:
            return _err("not_public", sha, 404)
        try:
            data = store.get(sha)
        except KeyError:
            return _err("missing_object", sha, 404)
        return Response(content=data, media_type="image/png")

    def _issued_row(printed: str) -> dict | None:
        return next(
            (row for row in app.state.issued if row.get("printed_code") == printed),
            None,
        )

    def _note_uncountable(
        *,
        reason: str,
        printed: str = "",
        pair_id: str = "",
        extra: dict | None = None,
    ) -> dict:
        rec = {
            "@type": "ZTE.UncountableSheet",
            "reason": reason,
            "printed_code": printed or pair_id,
            "pair_id": pair_id or printed,
            "recorded_at": utc_now(),
        }
        if extra:
            rec.update(extra)
        key = rec["printed_code"]
        if key and any(
            r.get("printed_code") == key and r.get("reason") == reason
            for r in app.state.uncountables
        ):
            return rec
        app.state.uncountables.append(rec)
        return rec

    def _committed_codes() -> list[str]:
        codes = []
        for c in app.state.commitments:
            wire = c.get("wire") or {}
            codes.append(wire.get("ballot_id") or c.get("pair_id"))
        codes.extend(app.state.mail_counted)
        return [str(u) for u in codes if u]

    def _mail_in_count(printed: str) -> bool:
        if printed in app.state.mail_counted:
            return True
        return printed in set(_committed_codes())

    def _reconcile(pid: str, mail_u: str, precinct_u: str) -> dict | Any:
        mail_row = _issued_row(mail_u)
        prec_row = _issued_row(precinct_u)
        if not mail_row or sheet_channel(mail_row) != "mail":
            return _err("unknown_mail", "RecordMailReceived first", 404)
        if str(mail_row.get("person_id") or "") != pid:
            return _err("person_mismatch", "mail U is another person", 409)
        if not prec_row or sheet_channel(prec_row) != "precinct":
            return _err("unknown_precinct", "RecordBallotIssued first", 404)
        if str(prec_row.get("person_id") or "") != pid:
            return _err("person_mismatch", "precinct U is another person", 409)
        if mail_u == precinct_u:
            return _err("same_u", "mail and precinct U must differ", 409)
        existing = next(
            (
                r
                for r in app.state.reconciliations
                if r.get("person_id") == pid
                and r.get("mail_u") == mail_u
                and r.get("precinct_u") == precinct_u
            ),
            None,
        )
        if existing:
            return {"accepted": True, "status": "accepted", "body": existing}
        night = _mail_in_count(mail_u)
        rec = {
            "@type": "ZTE.AbsenteeReconciliation",
            "person_id": pid,
            "mail_u": mail_u,
            "precinct_u": precinct_u,
            "night_included": night,
            "superseded_at": utc_now(),
        }
        app.state.reconciliations.append(rec)
        if not any(v.get("printed_code") == mail_u for v in app.state.voids):
            app.state.voids.append(
                {
                    "@type": "ZTE.SheetVoid",
                    "printed_code": mail_u,
                    "reason": "absentee_superseded",
                    "voided_at": rec["superseded_at"],
                }
            )
        return {"accepted": True, "status": "accepted", "body": rec}

    @app.post("/commands/{name}")
    def post_command(name: str, payload: dict[str, Any]) -> Any:
        if name in HARD_DELETE_NAMES:
            return _err(
                "hard_delete_forbidden",
                "Hard erase is a bug. Soft-delete only.",
                400,
            )
        body = payload.get("body") or {}
        meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
        actor = meta.get("actor_key_id")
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
            elif source == "twain":
                if twain is None:
                    return _err("no_twain", "ZTE_TWAIN_URL not set", 409)
                twain.scanner_role = role
                try:
                    cap = twain.emit_image()
                except Exception as e:
                    return _err("twain_failed", str(e), 409)
            elif source == "ipp":
                if ipp is None:
                    return _err("no_ipp", "ZTE_IPP_SCAN_URL not set", 409)
                ipp.scanner_role = role
                try:
                    cap = ipp.emit_image()
                except Exception as e:
                    return _err("ipp_failed", str(e), 409)
            else:
                cap = hopper.emit_image()
                if cap is None:
                    return _err("hopper_empty", "lab hopper is empty", 409)
            if "total" in cap or "cvr" in cap or "contest" in str(cap).lower():
                return _err("scanner_totals_forbidden", "images only", 400)
            if actor:
                cap["actor_key_id"] = actor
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
            if actor:
                cap["actor_key_id"] = actor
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
                    reviews=app.state.reviews,
                    strays=app.state.strays,
                    duplicates=app.state.duplicates,
                    bad_sigs=app.state.bad_sigs,
                    substitutions=app.state.substitutions,
                    sha_a=sha_a,
                    sha_b=sha_b,
                    book=book,
                    vote_for=body.get("vote_for") or {},
                    threshold=threshold,
                    pair_id=body.get("pair_id"),
                    issue_public_key_hex=pub,
                    container_id=body.get("container_id"),
                    device_id=body.get("device_id"),
                    scan_pass=body.get("scan_pass"),
                )
            except KeyError as e:
                return _err("missing_object", str(e), 404)
            except ValueError as e:
                return _err("wire_read_failed", str(e), 400)
            if not out["ok"]:
                rec = out["body"]
                board.publish(
                    {
                        k: rec[k]
                        for k in (
                            "@type",
                            "pair_id",
                            "png_sha256_a",
                            "png_sha256_b",
                            "detected_at",
                        )
                        if k in rec
                    }
                )
                _official_alert(notify, "disagreement")
                return JSONResponse(
                    status_code=409,
                    content={
                        "@type": "ZTE.Error",
                        "code": out["code"],
                        "message": "cameras disagree; occupancy still belongs to counters",
                        "body": rec,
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
                    reviews=app.state.reviews,
                    strays=app.state.strays,
                    duplicates=app.state.duplicates,
                    bad_sigs=app.state.bad_sigs,
                    substitutions=app.state.substitutions,
                    sha_a=sha,
                    sha_b=sha_b,
                    book=book,
                    vote_for=vote_for,
                    threshold=threshold,
                    pair_id=u,
                    issue_public_key_hex=pub,
                )
                if not out["ok"]:
                    _official_alert(notify, "disagreement")
                apply_note(app.state.note_commitment, out)
                committed.append(out)
            return {
                "accepted": True,
                "status": "accepted",
                "pairs": committed,
                "unmatched_a": unmatched_a,
                "unmatched_b": list(by_u.keys()),
            }
        if name == "RecordCheckIn":
            pid = (body.get("person_id") or "").strip()
            if not pid:
                return _err("missing_person", "body.person_id required", 400)
            if pid in app.state.check_ins:
                return _err("duplicate_checkin", "person already checked in", 409)
            app.state.check_ins.append(pid)
            return {"accepted": True, "status": "accepted", "person_id": pid}
        if name == "RecordBallotIssued":
            pid = (body.get("person_id") or "").strip()
            printed = (body.get("printed_code") or "").strip()
            if not pid or not printed:
                return _err("missing_field", "person_id and printed_code required", 400)
            if pid not in app.state.check_ins:
                return _err("not_checked_in", "RecordCheckIn first", 409)
            if any(row["printed_code"] == printed for row in app.state.issued):
                return _err("duplicate_u", "that U was already issued", 409)
            rec = {
                "@type": "ZTE.BallotIssued",
                "person_id": pid,
                "printed_code": printed,
                "channel": "precinct",
                "issued_at": utc_now(),
            }
            app.state.issued.append(rec)
            for row in list(app.state.issued):
                if str(row.get("person_id") or "") != pid:
                    continue
                if sheet_channel(row) != "mail":
                    continue
                mail_u = str(row.get("printed_code") or "")
                if mail_u:
                    _reconcile(pid, mail_u, printed)
            return {"accepted": True, "status": "accepted", "body": rec}
        if name == "RecordMailReceived":
            pid = (body.get("person_id") or "").strip()
            printed = (body.get("printed_code") or "").strip()
            if not pid or not printed:
                return _err("missing_field", "person_id and printed_code required", 400)
            if live_precinct_u(app.state.issued, app.state.voids, pid):
                return _err(
                    "already_voted_in_person",
                    "in-person overrides mail",
                    409,
                )
            if any(row["printed_code"] == printed for row in app.state.issued):
                return _err("duplicate_u", "that U was already issued", 409)
            rec = {
                "@type": "ZTE.BallotIssued",
                "person_id": pid,
                "printed_code": printed,
                "channel": "mail",
                "issued_at": utc_now(),
            }
            app.state.issued.append(rec)
            app.state.envelopes[printed] = empty_envelope(pid, printed, rec["issued_at"])
            return {"accepted": True, "status": "accepted", "body": rec}
        if name == "RecordSignatureReview":
            printed = (body.get("printed_code") or "").strip()
            env = app.state.envelopes.get(printed)
            if not env:
                return _err("unknown_envelope", "RecordMailReceived first", 404)
            try:
                apply_review(
                    env,
                    {
                        "printed_code": printed,
                        "tier": body.get("tier"),
                        "outcome": body.get("outcome"),
                        "party_id": body.get("party_id"),
                        "actor_key_id": actor,
                        "at": utc_now(),
                    },
                )
            except ValueError as e:
                code, _, msg = str(e).partition("|")
                return _err(code or "review_rejected", msg or str(e), 409)
            return {"accepted": True, "status": env["status"], "body": env}
        if name == "ChallengeMailEnvelope":
            printed = (body.get("printed_code") or "").strip()
            env = app.state.envelopes.get(printed)
            if not env:
                return _err("unknown_envelope", "RecordMailReceived first", 404)
            if env.get("status") not in {"needs_tier2", "challenged"}:
                return _err("not_mismatch", "challenge follows a mismatch review", 409)
            env["status"] = "challenged"
            env["challenge_reason"] = (body.get("reason") or "signature").strip()
            return {"accepted": True, "status": env["status"], "body": env}
        if name == "RecordCureNotice":
            printed = (body.get("printed_code") or "").strip()
            env = app.state.envelopes.get(printed)
            if not env:
                return _err("unknown_envelope", "RecordMailReceived first", 404)
            try:
                record_notice(env, utc_now())
            except ValueError as e:
                code, _, msg = str(e).partition("|")
                return _err(code or "notice_rejected", msg or str(e), 409)
            return {"accepted": True, "status": env["status"], "body": env}
        if name == "RecordCureReceived":
            printed = (body.get("printed_code") or "").strip()
            env = app.state.envelopes.get(printed)
            if not env:
                return _err("unknown_envelope", "RecordMailReceived first", 404)
            try:
                record_cure(env, utc_now())
            except ValueError as e:
                code, _, msg = str(e).partition("|")
                return _err(code or "cure_rejected", msg or str(e), 409)
            return {"accepted": True, "status": env["status"], "body": env}
        if name == "AcceptMailEnvelope":
            printed = (body.get("printed_code") or "").strip()
            env = app.state.envelopes.get(printed)
            if not env:
                return _err("unknown_envelope", "RecordMailReceived first", 404)
            try:
                accept_after_cure(
                    env,
                    str(actor or ""),
                    str(body.get("party_id") or ""),
                    utc_now(),
                )
            except ValueError as e:
                code, _, msg = str(e).partition("|")
                return _err(code or "accept_rejected", msg or str(e), 409)
            return {"accepted": True, "status": env["status"], "body": env}
        if name == "RecordMailCounted":
            printed = (body.get("printed_code") or "").strip()
            if not printed:
                return _err("missing_u", "body.printed_code required", 400)
            row = _issued_row(printed)
            if not row or sheet_channel(row) != "mail":
                return _err("unknown_sheet", "RecordMailReceived first", 404)
            pid = str(row.get("person_id") or "")
            if live_precinct_u(app.state.issued, app.state.voids, pid):
                return _err(
                    "already_voted_in_person",
                    "in-person overrides mail",
                    409,
                )
            if any(v.get("printed_code") == printed for v in app.state.voids):
                return _err("already_superseded", "mail U was superseded", 409)
            env = app.state.envelopes.get(printed)
            if not envelope_accepted(env):
                return _err(
                    "not_accepted",
                    "envelope signature must be accepted before count",
                    409,
                )
            if printed not in app.state.mail_counted:
                app.state.mail_counted.append(printed)
            return {
                "accepted": True,
                "status": "accepted",
                "printed_code": printed,
                "person_id": pid,
            }
        if name == "ReconcileAbsentee":
            pid = (body.get("person_id") or "").strip()
            mail_u = (body.get("mail_u") or "").strip()
            precinct_u = (body.get("precinct_u") or "").strip()
            if not pid or not mail_u or not precinct_u:
                return _err(
                    "missing_field",
                    "person_id, mail_u, and precinct_u required",
                    400,
                )
            return _reconcile(pid, mail_u, precinct_u)
        if name == "RecordWalkaway":
            pid = (body.get("person_id") or "").strip()
            if not pid:
                return _err("missing_person", "body.person_id required", 400)
            if pid not in app.state.check_ins:
                return _err("not_checked_in", "RecordCheckIn first", 409)
            if pid in app.state.walkaways:
                return {"accepted": True, "status": "accepted", "person_id": pid}
            app.state.walkaways.append(pid)
            return {"accepted": True, "status": "accepted", "person_id": pid}
        if name == "RecordSheetVoid":
            printed = (body.get("printed_code") or "").strip()
            reason = (body.get("reason") or "").strip()
            if not printed:
                return _err("missing_u", "body.printed_code required", 400)
            if reason not in VOID_REASONS:
                return _err("bad_reason", "reason is spoil, void, or fleeing", 400)
            if not any(row["printed_code"] == printed for row in app.state.issued):
                return _err("unknown_sheet", "RecordBallotIssued first", 404)
            rec = {
                "@type": "ZTE.SheetVoid",
                "printed_code": printed,
                "reason": reason,
                "voided_at": utc_now(),
            }
            app.state.voids.append(rec)
            return {"accepted": True, "status": "accepted", "body": rec}
        if name == "RecordUncountableSheet":
            printed = (body.get("printed_code") or body.get("pair_id") or "").strip()
            reason = (body.get("reason") or "").strip()
            if not printed:
                return _err("missing_u", "body.printed_code required", 400)
            if reason not in UNCOUNTABLE_REASONS:
                return _err(
                    "bad_reason",
                    "reason is counter_disagreement, torn, damaged, or blank_unprocessable",
                    400,
                )
            rec = _note_uncountable(
                reason=reason,
                printed=printed,
                pair_id=str(body.get("pair_id") or printed),
            )
            return {"accepted": True, "status": "accepted", "body": rec}
        if name == "RecordBallotInterpretation":
            printed = (body.get("printed_code") or "").strip()
            if not printed:
                return _err("missing_u", "body.printed_code required", 400)
            review = app.state.reviews.get(printed)
            if review is None:
                return _err("unknown_sheet", "CommitImagePair first", 404)
            try:
                apply_interpretation(
                    review,
                    {
                        **body,
                        "actor_key_id": actor,
                        "recorded_at": utc_now(),
                    },
                )
            except ValueError as e:
                code, _, msg = str(e).partition("|")
                status = 409 if code == "same_party" else 400
                return _err(code, msg or str(e), status)
            if review.get("disagreement"):
                _official_alert(notify, "disagreement")
            return {"accepted": True, "status": "accepted", "body": review}
        if name == "RecordVoterContact":
            printed = (body.get("printed_code") or "").strip()
            if not printed:
                return _err("missing_u", "body.printed_code required", 400)
            review = app.state.reviews.get(printed)
            env = app.state.envelopes.get(printed)
            if review is None and env is None:
                return _err("unknown_sheet", "unknown printed_code", 404)
            stamp = utc_now()
            if review is not None:
                try:
                    record_contact(
                        review,
                        {
                            "actor_key_id": actor,
                            "note": body.get("note"),
                            "recorded_at": stamp,
                        },
                    )
                except ValueError as e:
                    code, _, msg = str(e).partition("|")
                    return _err(code, msg or str(e), 400)
            if env is not None:
                contacts = list(env.get("contacts") or [])
                contacts.append(
                    {
                        "actor_key_id": actor,
                        "note": str(body.get("note") or "").strip()
                        or "contact voter about envelope",
                        "recorded_at": stamp,
                    }
                )
                env["contacts"] = contacts
            return {
                "accepted": True,
                "status": "accepted",
                "printed_code": printed,
                "review": review,
                "envelope": env,
            }
        if name == "RecordProvisionalHeld":
            pid = (body.get("person_id") or "").strip()
            if not pid:
                return _err("missing_person", "body.person_id required", 400)
            if pid not in app.state.check_ins:
                return _err("not_checked_in", "RecordCheckIn first", 409)
            if pid not in app.state.provisionals:
                app.state.provisionals.append(pid)
            return {"accepted": True, "status": "accepted", "person_id": pid}
        if name == "RecordUnusedStock":
            try:
                n = int(body.get("count"))
            except (TypeError, ValueError):
                return _err("bad_count", "body.count required", 400)
            if n < 0:
                return _err("bad_count", "unused stock cannot be negative", 400)
            app.state.unused_stock = n
            return {"accepted": True, "status": "accepted", "count": n}
        if name == "RecordImageSubstitution":
            orig = (body.get("original_png_sha256") or "").strip()
            cleaned = (body.get("cleaned_png_sha256") or "").strip()
            if not orig or not cleaned:
                return _err(
                    "missing_png",
                    "body.original_png_sha256 and cleaned_png_sha256 required",
                    400,
                )
            try:
                store.get(orig)
                store.get(cleaned)
            except KeyError as e:
                return _err("missing_object", str(e), 404)
            existing = substitution_for(app.state.substitutions, orig)
            rec = {
                "@type": "ZTE.ImageSubstitution",
                "original_png_sha256": orig,
                "cleaned_png_sha256": cleaned,
                "substituted_at": body.get("substituted_at") or utc_now(),
                "ballot_id": body.get("ballot_id"),
                "note": (
                    "Dual-scan is a gate. Public raster is oriented camera, "
                    "overlay stripped."
                ),
            }
            if existing and existing.get("cleaned_png_sha256") == cleaned:
                return {"accepted": True, "status": "accepted", "body": existing}
            app.state.substitutions.append(rec)
            return {"accepted": True, "status": "accepted", "body": rec}
        if name == "PublishImages":
            set_id = (body.get("image_set_id") or "").strip() or utc_now()
            try:
                doc = published_image_set(
                    list(app.state.commitments),
                    list(app.state.substitutions),
                    as_of=utc_now(),
                    image_set_id=set_id,
                )
            except ValueError as e:
                code = str(e)
                if code == "nothing_to_publish":
                    return _err(code, "CommitImagePair first", 409)
                if code == "missing_substitution":
                    return _err(
                        code,
                        "every commitment needs a canonical substitution",
                        409,
                    )
                return _err("publish_failed", code, 400)
            for sheet in doc["sheets"]:
                app.state.published_cleaned.add(sheet["cleaned_png_sha256"])
            app.state.published_sets[set_id] = doc
            board.publish(doc)
            fanout(
                bus,
                "zte:image-set-ready",
                {"kind": "ready", "image_set_id": set_id},
            )
            fanout(
                bus,
                "zte:counter-jobs",
                {"kind": "count", "image_set_id": set_id},
            )
            return {"accepted": True, "status": "accepted", "body": doc}
        return _err("unknown_command", f"no handler for {name}", 404)

    @app.get("/queries/{name}")
    def get_query(
        name: str,
        id: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        actor = (x_zte_actor_key_id or "").strip()
        if name == "VoterSheetJoin":
            if not actor:
                return _err("missing_actor", "X-ZTE-Actor-Key-Id required", 401)
            key = (id or "").strip()
            if not key:
                return _err("missing_id", "id is person_id or printed_code", 400)
            row = find_issued(list(app.state.issued), key)
            if row is None:
                return _err("unknown_join", key, 404)
            ok, hits = app.state.join_throttle.allow(actor)
            if not ok:
                event = {
                    "@type": "ZTE.JoinThrottleEvent",
                    "id": str(uuid.uuid4()),
                    "actor_key_id": actor,
                    "window_hits": hits,
                    "limit": app.state.join_throttle.limit,
                    "at": utc_now(),
                }
                app.state.join_events.append(event)
                board.publish(event)
                _official_alert(notify, "join_throttle")
                return _err(
                    "join_throttled",
                    "voter↔U join over hourly limit",
                    429,
                )
            return {
                "body": {
                    "@type": "ZTE.VoterSheetJoin",
                    "person_id": row.get("person_id"),
                    "printed_code": row.get("printed_code"),
                    "channel": sheet_channel(row),
                    "issued_at": row.get("issued_at"),
                }
            }
        if name == "JoinThrottleEvent":
            rows = list(app.state.join_events)
            key = (id or "").strip()
            if key:
                rec = next((r for r in reversed(rows) if r.get("id") == key), None)
                if rec is None:
                    rec = next(
                        (
                            r
                            for r in reversed(rows)
                            if r.get("actor_key_id") == key
                        ),
                        None,
                    )
                if rec is None:
                    return _err("unknown_join_throttle", key, 404)
                return {"body": rec}
            return {
                "body": {
                    "@type": "ZTE.JoinThrottleEventList",
                    "events": rows,
                }
            }
        if name == "UncountableSheets":
            rows = list(app.state.uncountables)
            key = (id or "").strip()
            if key:
                rec = next(
                    (
                        r
                        for r in reversed(rows)
                        if r.get("printed_code") == key or r.get("pair_id") == key
                    ),
                    None,
                )
                if rec is None:
                    return _err("unknown_uncountable", key, 404)
                return {"body": rec}
            return {
                "body": {
                    "@type": "ZTE.UncountableSheetList",
                    "sheets": rows,
                }
            }
        if name == "MailEnvelopeQueue":
            rows = list(app.state.envelopes.values())
            return {
                "body": {
                    "@type": "ZTE.MailEnvelopeQueue",
                    "cure_policy": cure_policy(),
                    "envelopes": rows,
                }
            }
        if name == "BallotReviewQueue":
            rows = list(app.state.reviews.values())
            key = (id or "").strip()
            if key:
                rec = app.state.reviews.get(key)
                if rec is None:
                    return _err("unknown_review", key, 404)
                return {"body": rec}
            return {
                "body": {
                    "@type": "ZTE.BallotReviewQueue",
                    "sheets": rows,
                }
            }
        if name == "ListCaptures":
            return {
                "body": {
                    "@type": "ZTE.CaptureList",
                    "captures": list(app.state.captures),
                }
            }
        if name == "CardInventory":
            return {
                "body": card_inventory(
                    list(app.state.commitments),
                    container_id=(id or "").strip() or None,
                )
            }
        if name == "AdjudicationLog":
            return {
                "body": adjudication_log(
                    app.state.reviews,
                    printed_code=(id or "").strip() or None,
                )
            }
        if name == "MarginalMarkQueue":
            return {"body": marginal_mark_queue(app.state.reviews)}
        if name == "CloseContestGallery":
            return {
                "body": close_contest_gallery(
                    app.state.reviews,
                    contest_id=(id or "").strip() or None,
                )
            }
        if name == "LogicAndAccuracy":
            return {"body": logic_and_accuracy(list(app.state.commitments))}
        if name == "ScannerCapabilities":
            if escl is not None:
                return {"body": escl.capabilities()}
            if twain is not None:
                return {"body": twain.capabilities()}
            if ipp is not None:
                return {"body": ipp.capabilities()}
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
        if name == "PrecinctClose":
            people, sheets = precinct_close(
                check_ins=list(app.state.check_ins),
                issued=list(app.state.issued),
                walkaways=list(app.state.walkaways),
                voids=list(app.state.voids),
                provisionals=list(app.state.provisionals),
                committed_codes=_committed_codes(),
                stuffing_extra=len(app.state.duplicates),
                unused=app.state.unused_stock,
                uncountable=list(app.state.uncountables),
            )
            return {"body": close_json(people, sheets, gp_unit_id=id or "precinct")}
        if name == "AbsenteeReconciliation":
            key = (id or "").strip()
            rows = list(app.state.reconciliations)
            if not key:
                return {
                    "body": {
                        "@type": "ZTE.AbsenteeReconciliationList",
                        "reconciliations": rows,
                    }
                }
            rec = next(
                (
                    r
                    for r in reversed(rows)
                    if r.get("person_id") == key
                    or r.get("mail_u") == key
                    or r.get("precinct_u") == key
                ),
                None,
            )
            if rec is None:
                return _err("unknown_reconciliation", key, 404)
            return {"body": rec}
        if name == "ImageSubstitution":
            key = (id or "").strip()
            rows = list(app.state.substitutions)
            if not rows:
                return _err("unknown_substitution", key or "none", 404)
            if not key:
                return {"body": rows[-1]}
            rec = substitution_for(rows, key)
            if rec is None:
                rec = next(
                    (s for s in reversed(rows) if s.get("cleaned_png_sha256") == key),
                    None,
                )
            if rec is None:
                return _err("unknown_substitution", key, 404)
            return {"body": rec}
        if name == "BadSheetSignature":
            key = (id or "").strip()
            rows = list(app.state.bad_sigs)
            if not rows:
                return _err("unknown_bad_signature", key or "none", 404)
            if not key:
                return {"body": rows[-1]}
            rec = next(
                (
                    s
                    for s in reversed(rows)
                    if s.get("png_sha256") == key or s.get("printed_code") == key
                ),
                None,
            )
            if rec is None:
                return _err("unknown_bad_signature", key, 404)
            return {"body": rec}
        if name == "DuplicateSheetEvent":
            key = (id or "").strip()
            rows = list(app.state.duplicates)
            if not rows:
                return _err("unknown_duplicate_sheet", key or "none", 404)
            if not key:
                return {"body": rows[-1]}
            rec = next(
                (d for d in reversed(rows) if d.get("printed_code") == key),
                None,
            )
            if rec is None:
                return _err("unknown_duplicate_sheet", key, 404)
            return {"body": rec}
        if name == "StrayMarkEvent":
            key = (id or "").strip()
            rows = list(app.state.strays)
            if not rows:
                return _err("unknown_stray", key or "none", 404)
            if not key:
                return {"body": rows[-1]}
            rec = next(
                (s for s in reversed(rows) if s.get("png_sha256") == key),
                None,
            )
            if rec is None:
                return _err("unknown_stray", key, 404)
            return {"body": rec}
        if name == "ScanDisagreement":
            key = (id or "").strip()
            rows = list(app.state.disagreements)
            if not rows:
                return _err("unknown_scan_disagreement", key or "none", 404)
            if not key:
                return {"body": rows[-1]}
            rec = next(
                (d for d in reversed(rows) if d.get("pair_id") == key),
                None,
            )
            if rec is None:
                return _err("unknown_scan_disagreement", key, 404)
            return {"body": rec}
        if name == "PublishedImageSet":
            key = (id or "").strip()
            if not key:
                if not app.state.published_sets:
                    return _err("unknown_published_set", "none", 404)
                rec = next(reversed(app.state.published_sets.values()))
                return {"body": rec}
            rec = app.state.published_sets.get(key)
            if rec is None:
                return _err("unknown_published_set", key, 404)
            return {"body": rec}
        return _err("unknown_query", f"no handler for {name}", 404)

    return app


def runtime_app() -> FastAPI:
    url = os.environ.get("ZTE_ESCL_URL", "").strip()
    twain_url = os.environ.get("ZTE_TWAIN_URL", "").strip()
    ipp_url = os.environ.get("ZTE_IPP_SCAN_URL", "").strip()
    store = MemoryObjectStore()
    escl = EsclImagingDriver(url, store=store) if url else None
    twain = TwainDirectImagingDriver(twain_url, store=store) if twain_url else None
    ipp = IppScanImagingDriver(ipp_url, store=store) if ipp_url else None
    return create_app(
        escl=escl, twain=twain, ipp=ipp, store=store, bus_driver=bus_from_env()
    )


app = runtime_app()
