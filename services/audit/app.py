"""Audit CQRS HTTP original prototype: observer intake and RLA sample.

Load-bearing HTTP is Go and Rust. This FastAPI file is the pytest host.
Not a tally. Not a veto. Full observer narrative stays permissioned. RLA seed
and sample list are public. Alpha is a knob. No XML.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, Header, Query, Request
from fastapi.responses import JSONResponse

_HERE = Path(__file__).resolve().parent
_REG = _HERE.parent / "registration"
_OBS = _HERE.parent / "observability"
_BB = _HERE.parent / "bulletin-board"
_COUNT = _HERE.parent / "counting"
_NOTIFY = _HERE.parent / "notification"
for p in (_HERE, _REG, _OBS, _BB, _COUNT, _NOTIFY):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from board import MemoryBulletinBoard, observe_board
from gelf import from_env as log_from_env
from notify import NullNotificationDriver, observe_notify
from observability import from_env as obs_from_env, observe_http
from occupancy import (
    from_env as occupancy_from_env,
    observe_occupancy,
    occupancy_wires_doc,
)
from observer import observer_report, public_index, utc_now
from rla import compare_paper, draw_sample, expand_sample, order_matches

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


def _err(code: str, message: str, status: int, extra: dict | None = None) -> JSONResponse:
    content: dict[str, Any] = {"@type": "ZTE.Error", "code": code, "message": message}
    if extra:
        content.update(extra)
    return JSONResponse(status_code=status, content=content)


def create_app(
    *,
    observability: Any | None = None,
    bulletin: Any | None = None,
    occupancy: Any | None = None,
    log: Any | None = None,
    notification_driver: Any | None = None,
) -> FastAPI:
    obs = observability if observability is not None else obs_from_env()
    logsink = log if log is not None else log_from_env()
    board = bulletin if bulletin is not None else MemoryBulletinBoard()
    board = observe_board(board, obs)
    occ = occupancy if occupancy is not None else occupancy_from_env(obs)
    occ = observe_occupancy(occ, obs)
    notify = notification_driver or NullNotificationDriver()
    notify = observe_notify(notify, obs)
    app = FastAPI(title="ZTE audit")
    app.state.observability = obs
    app.state.log = logsink
    app.state.bulletin = board
    app.state.occupancy = occ
    app.state.notification = notify
    app.state.reports: list[dict] = []
    app.state.samples: dict[str, dict] = {}
    app.state.comparisons: dict[str, dict] = {}
    app.state.tampers: dict[str, dict] = {}
    app.state.biases: dict[str, dict] = {}
    app.state.discrepancies: dict[str, dict] = {}
    app.state.paper_splits: dict[str, dict] = {}

    def _occupancy_tamper(set_id: str, summary: str) -> dict:
        existing = app.state.tampers.get(set_id)
        if existing is not None:
            return existing
        tamper = {
            "@type": "ZTE.OccupancyTamper",
            "image_set_id": set_id,
            "summary": summary,
            "detected_at": utc_now(),
        }
        app.state.tampers[set_id] = tamper
        board.publish(tamper)
        _official_alert(notify, "disagreement")
        return tamper

    def _openapi() -> dict:
        return yaml.safe_load(SPEC_PATH.read_text())

    app.openapi = _openapi

    @app.get("/health")
    def health() -> dict:
        return {
            "ok": True,
            "service": "audit",
            "reports": len(app.state.reports),
            "rla_samples": len(app.state.samples),
            "observability": type(obs).__name__,
            "bulletin": type(board).__name__,
            "notification": type(getattr(notify, "inner", notify)).__name__,
        }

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
            if actor:
                rec["actor_key_id"] = actor
            app.state.reports.append(rec)
            index = public_index(app.state.reports, as_of=rec["submitted_at"])
            board.publish(index)
            return {"accepted": True, "status": "accepted", "body": rec}
        if name == "DrawRLASample":
            seed = (body.get("seed") or "").strip()
            set_id = (body.get("image_set_id") or "").strip()
            ids = body.get("ids") or []
            try:
                alpha = float(body.get("alpha"))
                margin = float(body.get("diluted_margin"))
            except (TypeError, ValueError):
                return _err("missing_knob", "body.alpha and diluted_margin required", 400)
            if not seed or not set_id or not isinstance(ids, list) or not ids:
                return _err(
                    "missing_field",
                    "body.seed, image_set_id, and ids required",
                    400,
                )
            n = body.get("n")
            if n is not None:
                try:
                    n = int(n)
                except (TypeError, ValueError):
                    return _err("bad_n", "body.n must be an integer", 400)
            try:
                rec = draw_sample(
                    [str(x) for x in ids],
                    seed=seed,
                    alpha=alpha,
                    diluted_margin=margin,
                    image_set_id=set_id,
                    as_of=utc_now(),
                    contest_id=(body.get("contest_id") or "").strip() or None,
                    n=n,
                )
            except ValueError as e:
                code = str(e)
                return _err(code, code, 400)
            claimed = body.get("order")
            if claimed is not None:
                if not order_matches(rec, [str(x) for x in claimed]):
                    bias = app.state.biases.get(set_id)
                    if bias is None:
                        bias = {
                            "@type": "ZTE.RLASampleBias",
                            "image_set_id": set_id,
                            "seed": seed,
                            "detected_at": utc_now(),
                        }
                        app.state.biases[set_id] = bias
                        board.publish(bias)
                    return JSONResponse(
                        status_code=409,
                        content={
                            "@type": "ZTE.Error",
                            "code": "biased_sample",
                            "message": "claimed order does not match public seed",
                            "body": bias,
                        },
                    )
            existing = next(
                (
                    s
                    for s in app.state.samples.values()
                    if s.get("image_set_id") == set_id and s.get("seed") == seed
                ),
                None,
            )
            if existing is not None:
                if existing.get("order_sha256") == rec["order_sha256"]:
                    return {"accepted": True, "status": "accepted", "body": existing}
                return _err("duplicate_sample", "that seed already drew this set", 409)
            app.state.samples[rec["id"]] = rec
            board.publish(rec)
            return {"accepted": True, "status": "accepted", "body": rec}
        if name == "ExpandRLASample":
            sid = (body.get("id") or "").strip()
            ids = body.get("ids") or []
            try:
                extra = int(body.get("extra"))
            except (TypeError, ValueError):
                return _err("bad_n", "body.extra required", 400)
            rec = app.state.samples.get(sid)
            if rec is None:
                return _err("unknown_sample", sid, 404)
            if not isinstance(ids, list) or not ids:
                return _err("missing_field", "body.ids is the committed universe", 400)
            try:
                out = expand_sample(rec, [str(x) for x in ids], extra=extra)
            except ValueError as e:
                return _err(str(e), str(e), 400)
            out["as_of"] = utc_now()
            app.state.samples[sid] = out
            board.publish(out)
            return {"accepted": True, "status": "accepted", "body": out}
        if name == "RecordRLAComparison":
            sid = (body.get("sample_id") or "").strip()
            ballot_id = (body.get("ballot_id") or "").strip()
            paper = body.get("paper_marks") or []
            rec = app.state.samples.get(sid)
            if rec is None:
                return _err("unknown_sample", sid, 404)
            if body.get("cvr_wire") is not None:
                return _err(
                    "clerk_cvr_forbidden",
                    "occupancy bits come from CounterAgreement, not the command body",
                    400,
                )
            if not ballot_id or not isinstance(paper, list):
                return _err(
                    "missing_field",
                    "body.sample_id, ballot_id, and paper_marks required",
                    400,
                )
            if ballot_id not in (rec.get("order") or []):
                return _err("not_in_sample", ballot_id, 400)
            set_id = rec.get("image_set_id") or ""
            st = occ.agreement_status(set_id)
            if st == "disagreed":
                return _err(
                    "counter_disagreement",
                    "counters disagree; no occupancy to audit",
                    409,
                )
            if st == "tampered":
                tamper = _occupancy_tamper(
                    set_id,
                    "OccupancyWires.wires_sha256 does not match wires",
                )
                return _err(
                    "occupancy_tamper",
                    tamper["summary"],
                    409,
                    extra={"body": tamper},
                )
            cvr = occ.agreed_wire(set_id, ballot_id)
            if cvr is None:
                if st == "agreed":
                    return _err("unknown_occupancy_sheet", ballot_id, 404)
                return _err(
                    "no_agreed_occupancy",
                    "need three matching occupancy reports",
                    409,
                )
            try:
                out = compare_paper(
                    rec,
                    ballot_id=ballot_id,
                    cvr_wire=cvr,
                    paper_marks=paper,
                    detected_at=utc_now(),
                )
            except ValueError as e:
                return _err(str(e), str(e), 400)
            key = f"{sid}:{ballot_id}"
            existing = app.state.comparisons.get(key)
            if existing is not None:
                if existing.get("status") == out["status"]:
                    if out["disagreement"] is not None:
                        return _err(
                            "rla_discrepancy"
                            if out["status"] == "cvr_mismatch"
                            else "paper_disagreement",
                            existing["disagreement"]["summary"],
                            409,
                            extra={"body": existing["disagreement"]},
                        )
                    return {"accepted": True, "status": "accepted", "body": existing}
                return _err("duplicate_comparison", "that sheet already compared differently", 409)
            app.state.comparisons[key] = out
            if out["status"] == "cvr_mismatch":
                mismatched = list(rec.get("mismatched_ballot_ids") or [])
                if ballot_id not in mismatched:
                    mismatched.append(ballot_id)
                rec["mismatched_ballot_ids"] = mismatched
                rec["mismatch_count"] = len(mismatched)
                board.publish(rec)
                board.publish(out["disagreement"])
                app.state.discrepancies[key] = out["disagreement"]
                _official_alert(notify, "disagreement")
                return _err(
                    "rla_discrepancy",
                    out["disagreement"]["summary"],
                    409,
                    extra={"body": out["disagreement"]},
                )
            if out["status"] == "paper_disagreed":
                app.state.paper_splits[key] = out["disagreement"]
                board.publish(out["disagreement"])
                _official_alert(notify, "disagreement")
                return _err(
                    "paper_disagreement",
                    out["disagreement"]["summary"],
                    409,
                    extra={"body": out["disagreement"]},
                )
            matches = int(rec.get("match_count") or 0) + 1
            rec["match_count"] = matches
            board.publish(rec)
            return {"accepted": True, "status": "accepted", "body": out}
        return _err("unknown_command", f"no handler for {name}", 404)

    @app.get("/queries/{name}")
    def get_query(
        name: str,
        id: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        del x_zte_actor_key_id
        if name == "ObserverReportIndex":
            as_of = utc_now()
            if app.state.reports:
                as_of = app.state.reports[-1].get("submitted_at") or as_of
            rec = public_index(app.state.reports, as_of=as_of)
            precinct = (id or "").strip()
            if precinct:
                rec["rows"] = [r for r in rec["rows"] if r.get("precinct_id") == precinct]
                rec["report_count"] = sum(int(r.get("count") or 0) for r in rec["rows"])
                if not rec["rows"]:
                    return _err("unknown_precinct", precinct, 404)
            return {"body": rec}
        if name == "RLASample":
            key = (id or "").strip()
            if not key:
                return _err("missing_id", "query id is the sample or image_set_id", 400)
            rec = app.state.samples.get(key)
            if rec is None:
                rec = next(
                    (s for s in app.state.samples.values() if s.get("image_set_id") == key),
                    None,
                )
            if rec is None:
                return _err("unknown_sample", key, 404)
            return {"body": rec}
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
            if st == "tampered":
                tamper = _occupancy_tamper(
                    set_id,
                    "OccupancyWires.wires_sha256 does not match wires",
                )
                return _err(
                    "occupancy_tamper",
                    tamper["summary"],
                    409,
                    extra={"body": tamper},
                )
            wires = occ.agreed_wires(set_id)
            if wires is None:
                return _err("no_agreed_occupancy", "need three matching occupancy reports", 409)
            return {"body": occupancy_wires_doc(set_id, wires)}
        if name == "OccupancyTamper":
            set_id = (id or "").strip()
            if not set_id:
                return _err("missing_id", "query id is the image_set_id", 400)
            rec = app.state.tampers.get(set_id)
            if rec is None:
                return _err("unknown_tamper", set_id, 404)
            return {"body": rec}
        if name == "RLASampleBias":
            set_id = (id or "").strip()
            if not set_id:
                return _err("missing_id", "query id is the image_set_id", 400)
            rec = app.state.biases.get(set_id)
            if rec is None:
                return _err("unknown_bias", set_id, 404)
            return {"body": rec}
        if name == "RLADiscrepancy":
            key = (id or "").strip()
            if not key:
                return _err("missing_id", "query id is sample_id:ballot_id", 400)
            rec = app.state.discrepancies.get(key)
            if rec is None:
                rec = next(
                    (
                        d
                        for d in app.state.discrepancies.values()
                        if d.get("ballot_id") == key
                    ),
                    None,
                )
            if rec is None:
                return _err("unknown_discrepancy", key, 404)
            return {"body": rec}
        if name == "RLAPaperDisagreement":
            key = (id or "").strip()
            if not key:
                return _err("missing_id", "query id is sample_id:ballot_id", 400)
            rec = app.state.paper_splits.get(key)
            if rec is None:
                rec = next(
                    (
                        d
                        for d in app.state.paper_splits.values()
                        if d.get("ballot_id") == key
                    ),
                    None,
                )
            if rec is None:
                return _err("unknown_paper_disagreement", key, 404)
            return {"body": rec}
        return _err("unknown_query", f"no handler for {name}", 404)

    return app


def runtime_app() -> FastAPI:
    return create_app()


app = runtime_app()
