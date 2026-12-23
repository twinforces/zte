"""Counting CQRS HTTP original prototype: occupancy reports, agreement, mulligan.

Load-bearing HTTP is Go and Rust. This FastAPI file is the pytest host.
Why no average: a cheating stack must shout. Why TriggerMulligan records a
decision: software does not void a contest because a detector fired. No XML.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import base64

import yaml
from fastapi import FastAPI, Header, Query, Request
from fastapi.responses import JSONResponse, Response

_HERE = Path(__file__).resolve().parent
_REG = _HERE.parent / "registration"
_OBS = _HERE.parent / "observability"
_BB = _HERE.parent / "bulletin-board"
_NOTIFY = _HERE.parent / "notification"
for p in (_HERE, _REG, _OBS, _BB, _NOTIFY):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from agree import compare_occupancy, utc_now
from board import MemoryBulletinBoard, observe_board
from nist_out import compare_counter_reports
from gelf import from_env as log_from_env
from notify import NullNotificationDriver, observe_notify
from observability import from_env as obs_from_env, observe_http
from occupancy import MemoryOccupancy, observe_occupancy, occupancy_wires_doc
from virtual_shuffle import virtual_shuffle
from writein import (
    apply_writein_cure,
    crop_occupied_writeins,
    empty_writein_cure,
    resolve_writein_humans,
    suggest_typed_names,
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
    """EEL-derived official push. Set ids stay off the payload. Failure must not unwind."""
    try:
        notify.send(
            "official",
            {"@type": "ZTE.OfficialAlert", "kind": kind, "at": utc_now()},
        )
    except Exception:
        return


def _err(code: str, message: str, status: int, extra: dict | None = None) -> JSONResponse:
    content: dict[str, Any] = {"@type": "ZTE.Error", "code": code, "message": message}
    if extra:
        content.update(extra)
    return JSONResponse(status_code=status, content=content)


def _has_hashes(row: dict) -> bool:
    return bool(
        row.get("cvr_report_sha256")
        and row.get("contest_result_sha256")
        and row.get("interpretation_log_sha256")
    )


def _same_payload(stored: dict, incoming: dict) -> bool:
    keys = (
        "wires",
        "cvr_report_sha256",
        "contest_result_sha256",
        "interpretation_log_sha256",
    )
    return all(stored.get(k) == incoming.get(k) for k in keys)


def decide_agreement(rows: list[dict], image_set_id: str) -> dict:
    """Exactly three distinct counters. Occupancy bits and/or NIST hashes. Never average."""
    occupancy = all(isinstance(r.get("wires"), list) for r in rows)
    hashes = all(_has_hashes(r) for r in rows)
    if not occupancy and not hashes:
        raise ValueError("need wires or NIST hashes")
    out = None
    if occupancy:
        out = compare_occupancy(
            [{"counter_id": r["counter_id"], "wires": r["wires"]} for r in rows],
            image_set_id=image_set_id,
        )
    if hashes:
        hash_out = compare_counter_reports(rows, image_set_id=image_set_id)
        if out is None or (out.get("disagreement") is None and hash_out.get("disagreement")):
            out = hash_out
        elif out.get("disagreement") is None:
            out = hash_out
    assert out is not None
    return out


def create_app(
    *,
    observability: Any | None = None,
    occupancy: Any | None = None,
    bulletin: Any | None = None,
    log: Any | None = None,
    notification_driver: Any | None = None,
) -> FastAPI:
    obs = observability if observability is not None else obs_from_env()
    logsink = log if log is not None else log_from_env()
    occ = occupancy if occupancy is not None else MemoryOccupancy()
    occ = observe_occupancy(occ, obs)
    board = bulletin if bulletin is not None else MemoryBulletinBoard()
    board = observe_board(board, obs)
    notify = notification_driver or NullNotificationDriver()
    notify = observe_notify(notify, obs)
    app = FastAPI(title="ZTE counting")
    app.state.observability = obs
    app.state.log = logsink
    app.state.occupancy = occ
    app.state.bulletin = board
    app.state.notification = notify
    app.state.reports: dict[str, list[dict]] = {}
    app.state.agreements: dict[str, dict] = {}
    app.state.disagreements: dict[str, dict] = {}
    app.state.uncountables: list[dict] = []
    app.state.mulligans: list[dict] = []
    app.state.shuffles: dict[str, dict] = {}
    app.state.writein_crops: dict[str, dict] = {}
    app.state.writein_cures: dict[str, dict] = {}
    app.state.typed_names: list[str] = []
    app.state.writein_marks: dict[str, dict] = {}
    app.state.writein_disagreements: dict[str, dict] = {}
    app.state.tampers: dict[str, dict] = {}

    def _openapi() -> dict:
        return yaml.safe_load(SPEC_PATH.read_text())

    app.openapi = _openapi

    @app.get("/health")
    def health() -> dict:
        n = sum(len(v) for v in app.state.reports.values())
        return {
            "ok": True,
            "service": "counting",
            "reports": n,
            "agreements": len(app.state.agreements),
            "observability": type(obs).__name__,
            "bulletin": type(board).__name__,
            "notification": type(getattr(notify, "inner", notify)).__name__,
        }

    @app.get("/writein-crops/{crop_id}")
    def get_writein_crop(crop_id: str) -> Any:
        crop = app.state.writein_crops.get(crop_id)
        if crop is None:
            return _err("unknown_crop", crop_id, 404)
        return Response(content=crop["png"], media_type="image/png")

    @app.middleware("http")
    async def observe_cqrs(request: Request, call_next):
        ctype = (request.headers.get("content-type") or "").lower()
        if "xml" in ctype:
            return _err("xml_forbidden", "CQRS is JSON. No XML on this wire.", 400)
        response = await observe_http(obs, request, call_next, log=logsink)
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
        meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
        actor = meta.get("actor_key_id")
        if name == "RecordCounterReport":
            counter_id = (body.get("counter_id") or "").strip()
            set_id = (body.get("image_set_id") or "").strip()
            if not counter_id or not set_id:
                return _err(
                    "missing_field",
                    "body.counter_id and body.image_set_id required",
                    400,
                )
            wires = body.get("wires")
            if wires is not None and not isinstance(wires, list):
                return _err("bad_wires", "body.wires must be a list of WireBallot", 400)
            row = {
                "@type": "ZTE.CounterReport",
                "counter_id": counter_id,
                "image_set_id": set_id,
                "cvr_report_sha256": body.get("cvr_report_sha256"),
                "contest_result_sha256": body.get("contest_result_sha256"),
                "interpretation_log_sha256": body.get("interpretation_log_sha256"),
                "completed_at": body.get("completed_at") or utc_now(),
            }
            if actor:
                row["actor_key_id"] = actor
            if wires is not None:
                row["wires"] = wires
            if wires is None and not _has_hashes(row):
                return _err(
                    "missing_payload",
                    "body.wires or NIST hashes required",
                    400,
                )
            bucket = app.state.reports.setdefault(set_id, [])
            existing = next((r for r in bucket if r["counter_id"] == counter_id), None)
            if existing is not None:
                if _same_payload(existing, row):
                    return {"accepted": True, "status": "accepted", "body": existing}
                return _err(
                    "duplicate_counter",
                    "that counter already reported a different payload",
                    409,
                )
            if len(bucket) >= 3:
                return _err("triple_full", "already have three counters for this set", 409)
            bucket.append(row)
            if len(bucket) < 3:
                return {"accepted": True, "status": "accepted", "body": row}
            try:
                out = decide_agreement(bucket, set_id)
            except ValueError as e:
                bucket.pop()
                return _err("missing_payload", str(e), 400)
            app.state.agreements[set_id] = out["agreement"]
            if out["disagreement"] is not None:
                app.state.disagreements[set_id] = out["disagreement"]
                occ.put_disagreed(set_id)
                ballot_ids = {
                    str(w.get("ballot_id") or "")
                    for r in bucket
                    for w in (r.get("wires") or [])
                    if w.get("ballot_id")
                }
                if not ballot_ids:
                    ballot_ids = {set_id}
                for bid in sorted(ballot_ids):
                    rec = {
                        "@type": "ZTE.UncountableSheet",
                        "reason": "counter_disagreement",
                        "printed_code": bid,
                        "image_set_id": set_id,
                        "recorded_at": out["disagreement"]["detected_at"],
                    }
                    if not any(
                        u.get("printed_code") == bid and u.get("image_set_id") == set_id
                        for u in app.state.uncountables
                    ):
                        app.state.uncountables.append(rec)
                board.publish(out["agreement"])
                board.publish(out["disagreement"])
                _official_alert(notify, "disagreement")
                return _err(
                    "counter_disagreement",
                    "counters disagree; no silent average",
                    409,
                    extra={
                        "body": out["disagreement"],
                        "uncountable": [
                            u
                            for u in app.state.uncountables
                            if u.get("image_set_id") == set_id
                        ],
                    },
                )
            wires_agreed = bucket[0].get("wires")
            if wires_agreed:
                occ.put_agreed(set_id, wires_agreed)
                occ_doc = occupancy_wires_doc(set_id, wires_agreed)
                out["agreement"]["occupancy_sha256"] = occ_doc["wires_sha256"]
                app.state.agreements[set_id] = out["agreement"]
                board.publish(occ_doc)
            board.publish(out["agreement"])
            return {
                "accepted": True,
                "status": "accepted",
                "body": row,
                "agreement": out["agreement"],
            }
        if name == "TriggerMulligan":
            reason = (body.get("reason") or "").strip()
            if not reason:
                return _err("missing_reason", "body.reason required", 400)
            rec = {
                "@type": "ZTE.Mulligan",
                "reason": reason,
                "recorded_at": utc_now(),
            }
            if actor:
                rec["actor_key_id"] = actor
            if body.get("contest_id"):
                rec["contest_id"] = body.get("contest_id")
            if body.get("image_set_id"):
                rec["image_set_id"] = body.get("image_set_id")
            app.state.mulligans.append(rec)
            board.publish(rec)
            _official_alert(notify, "mulligan")
            return {"accepted": True, "status": "accepted", "body": rec}
        if name == "RecordVirtualShuffle":
            seed = (body.get("seed") or "").strip()
            counter_id = (body.get("counter_id") or "").strip()
            set_id = (body.get("image_set_id") or "").strip()
            items = body.get("items")
            if not seed or not counter_id or not set_id:
                return _err(
                    "missing_field",
                    "body.seed, counter_id, and image_set_id required",
                    400,
                )
            if not isinstance(items, list) or not items:
                return _err("missing_items", "body.items is the committed set", 400)
            key = f"{set_id}:{counter_id}"
            out = virtual_shuffle(
                items,
                seed=seed,
                counter_id=counter_id,
                image_set_id=set_id,
                shuffled_at=body.get("shuffled_at"),
            )
            rec = out["record"]
            existing = app.state.shuffles.get(key)
            if existing is not None:
                if existing.get("order_sha256") == rec["order_sha256"] and existing.get("seed") == seed:
                    return {"accepted": True, "status": "accepted", "body": existing}
                return _err(
                    "duplicate_shuffle",
                    "that counter already shuffled this set differently",
                    409,
                )
            app.state.shuffles[key] = rec
            board.publish(rec)
            return {
                "accepted": True,
                "status": "accepted",
                "body": rec,
                "items": out["items"],
            }
        if name == "CropOccupiedWriteIns":
            book = body.get("book")
            wire = body.get("wire")
            b64 = (body.get("png_base64") or "").strip()
            if not isinstance(book, dict) or not isinstance(wire, dict) or not b64:
                return _err(
                    "missing_field",
                    "body.book, wire, and png_base64 required",
                    400,
                )
            try:
                png = base64.b64decode(b64)
            except Exception:
                return _err("bad_png", "png_base64 is not base64", 400)
            if not png.startswith(b"\x89PNG"):
                return _err("not_png", "camera ingest is PNG", 400)
            try:
                crops = crop_occupied_writeins(book, wire, png)
            except Exception as e:
                return _err("crop_failed", str(e), 400)
            listed = []
            for crop in crops:
                cid = crop["id"]
                app.state.writein_crops[cid] = crop
                if cid not in app.state.writein_cures:
                    app.state.writein_cures[cid] = empty_writein_cure(
                        crop_id=cid,
                        ballot_id=str(crop.get("ballot_id") or ""),
                        contest_id=str(crop.get("contest_id") or ""),
                        option_id=str(crop.get("option_id") or ""),
                    )
                listed.append({k: v for k, v in crop.items() if k != "png"})
            return {"accepted": True, "status": "accepted", "crops": listed}
        if name == "RecordWriteInCure":
            crop_id = (body.get("crop_id") or "").strip()
            if not crop_id:
                return _err("missing_field", "body.crop_id required", 400)
            crop = app.state.writein_crops.get(crop_id)
            if crop is None:
                return _err("unknown_crop", crop_id, 404)
            row = app.state.writein_cures.get(crop_id)
            if row is None:
                row = empty_writein_cure(
                    crop_id=crop_id,
                    ballot_id=str(crop.get("ballot_id") or ""),
                    contest_id=str(crop.get("contest_id") or ""),
                    option_id=str(crop.get("option_id") or ""),
                )
                app.state.writein_cures[crop_id] = row
            try:
                apply_writein_cure(
                    row,
                    {
                        **body,
                        "actor_key_id": actor or body.get("actor_id"),
                    },
                    decided_at=body.get("decided_at") or utc_now(),
                )
            except ValueError as e:
                code, _, msg = str(e).partition("|")
                return _err(code, msg or str(e), 400)
            typed = " ".join(str(body.get("typed_name") or "").split())
            if typed and typed not in app.state.typed_names:
                app.state.typed_names.append(typed)
            if row.get("disagreement") is not None:
                app.state.writein_disagreements[crop_id] = row["disagreement"]
                board.publish(row["disagreement"])
                _official_alert(notify, "disagreement")
                return _err(
                    "writein_disagreement",
                    "human write-in names differ; no silent majority",
                    409,
                    extra={"body": row["disagreement"], "cure": row},
                )
            return {"accepted": True, "status": "accepted", "body": row}
        if name == "RecordWriteInMarks":
            crop_id = (body.get("crop_id") or "").strip()
            registered = body.get("registered") or []
            marks = body.get("marks") or []
            if not crop_id:
                return _err("missing_field", "body.crop_id required", 400)
            if crop_id not in app.state.writein_crops:
                return _err("unknown_crop", crop_id, 404)
            if not isinstance(registered, list) or not isinstance(marks, list):
                return _err("bad_marks", "registered and marks are lists", 400)
            try:
                out = resolve_writein_humans(
                    marks,
                    list(registered),
                    crop_id=crop_id,
                    decided_at=body.get("decided_at"),
                )
            except ValueError as e:
                return _err("bad_marks", str(e), 400)
            existing = app.state.writein_marks.get(crop_id)
            if existing is not None:
                if existing.get("status") == out["status"] and existing.get("choice") == out.get("choice"):
                    return {"accepted": True, "status": "accepted", "body": existing}
                return _err(
                    "duplicate_marks",
                    "that crop already has a different human resolution",
                    409,
                )
            app.state.writein_marks[crop_id] = out
            if out["disagreement"] is not None:
                app.state.writein_disagreements[crop_id] = out["disagreement"]
                board.publish(out["disagreement"])
                _official_alert(notify, "disagreement")
                return _err(
                    "writein_disagreement",
                    "human write-in marks differ; no silent majority",
                    409,
                    extra={"body": out["disagreement"]},
                )
            return {"accepted": True, "status": "accepted", "body": out}
        return _err("unknown_command", f"no handler for {name}", 404)

    @app.get("/queries/{name}")
    def get_query(
        name: str,
        id: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        del x_zte_actor_key_id
        if name == "CounterAgreement":
            set_id = (id or "").strip()
            if not set_id:
                return _err("missing_id", "query id is the image_set_id", 400)
            agreement = app.state.agreements.get(set_id)
            if agreement is None:
                n = len(app.state.reports.get(set_id) or [])
                return _err(
                    "incomplete_triple",
                    f"need three reports; have {n}",
                    409,
                )
            payload: dict[str, Any] = {"body": agreement}
            dis = app.state.disagreements.get(set_id)
            if dis is not None:
                payload["disagreement"] = dis
            return payload
        if name == "CounterDisagreement":
            set_id = (id or "").strip()
            if not set_id:
                return {
                    "body": {
                        "@type": "ZTE.CounterDisagreementList",
                        "rows": list(app.state.disagreements.values()),
                        "uncountable": list(app.state.uncountables),
                    }
                }
            rec = app.state.disagreements.get(set_id)
            if rec is None:
                return _err("unknown_disagreement", set_id, 404)
            return {"body": rec}
        if name == "UncountableSheets":
            rows = list(app.state.uncountables)
            key = (id or "").strip()
            if key:
                rec = next(
                    (
                        r
                        for r in reversed(rows)
                        if r.get("printed_code") == key or r.get("image_set_id") == key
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
        if name == "OccupancyWires":
            set_id = (id or "").strip()
            if not set_id:
                return _err("missing_id", "query id is the image_set_id", 400)
            st = occ.agreement_status(set_id)
            if st == "disagreed":
                return _err(
                    "counter_disagreement",
                    "counters disagree; no occupancy to audit",
                    409,
                )
            wires = occ.agreed_wires(set_id)
            if wires is None:
                return _err("no_agreed_occupancy", "need three matching occupancy reports", 409)
            doc = occupancy_wires_doc(set_id, wires)
            agr = app.state.agreements.get(set_id) or {}
            claimed = agr.get("occupancy_sha256")
            if claimed and claimed != doc["wires_sha256"]:
                tamper = app.state.tampers.get(set_id)
                if tamper is None:
                    tamper = {
                        "@type": "ZTE.OccupancyTamper",
                        "image_set_id": set_id,
                        "summary": "CounterAgreement.occupancy_sha256 does not match wires",
                        "detected_at": utc_now(),
                    }
                    app.state.tampers[set_id] = tamper
                    board.publish(tamper)
                    _official_alert(notify, "disagreement")
                return _err(
                    "occupancy_tamper",
                    tamper["summary"],
                    409,
                    extra={"body": tamper},
                )
            return {"body": doc}
        if name == "OccupancyTamper":
            set_id = (id or "").strip()
            if not set_id:
                return _err("missing_id", "query id is the image_set_id", 400)
            rec = app.state.tampers.get(set_id)
            if rec is None:
                return _err("unknown_tamper", set_id, 404)
            return {"body": rec}
        if name == "WriteInCureQueue":
            rows = list(app.state.writein_cures.values())
            key = (id or "").strip()
            if key:
                rec = app.state.writein_cures.get(key)
                if rec is None:
                    return _err("unknown_writein_cure", key, 404)
                return {"body": rec}
            return {
                "body": {
                    "@type": "ZTE.WriteInCureQueue",
                    "crops": rows,
                    "typed_names": list(app.state.typed_names),
                }
            }
        if name == "WriteInNameHints":
            prefix = (id or "").strip()
            return {
                "body": {
                    "@type": "ZTE.WriteInNameHints",
                    "query": prefix,
                    "names": suggest_typed_names(prefix, list(app.state.typed_names)),
                }
            }
        if name == "WriteInMarks":
            crop_id = (id or "").strip()
            if not crop_id:
                return _err("missing_id", "query id is the crop_id", 400)
            rec = app.state.writein_marks.get(crop_id)
            if rec is None:
                return _err("unknown_writein_marks", crop_id, 404)
            return {"body": rec}
        if name == "WriteInDisagreement":
            crop_id = (id or "").strip()
            if not crop_id:
                return _err("missing_id", "query id is the crop_id", 400)
            rec = app.state.writein_disagreements.get(crop_id)
            if rec is None:
                return _err("unknown_writein_disagreement", crop_id, 404)
            return {"body": rec}
        if name == "VirtualShuffle":
            key = (id or "").strip()
            if not key:
                return _err("missing_id", "query id is image_set_id:counter_id", 400)
            rec = app.state.shuffles.get(key)
            if rec is None:
                rec = next(
                    (
                        s
                        for s in app.state.shuffles.values()
                        if s.get("image_set_id") == key
                    ),
                    None,
                )
            if rec is None:
                return _err("unknown_shuffle", key, 404)
            return {"body": rec}
        if name == "Mulligan":
            key = (id or "").strip()
            rows = list(app.state.mulligans)
            if not rows:
                return _err("unknown_mulligan", key or "none", 404)
            if not key:
                return {"body": rows[-1]}
            rec = next((m for m in reversed(rows) if m.get("image_set_id") == key), None)
            if rec is None:
                return _err("unknown_mulligan", key, 404)
            return {"body": rec}
        return _err("unknown_query", f"no handler for {name}", 404)

    return app


def runtime_app() -> FastAPI:
    return create_app()


app = runtime_app()
