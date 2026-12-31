"""Registration CQRS HTTP original prototype (REST + JSON only).

Load-bearing HTTP is Go and Rust. This FastAPI file is the pytest host.
Why no hard-delete handler: shipping one is a bug. Why pending-then-endorse:
remaining toxic roll mutations still co-sign. Most commands are one live key.
CompensateCommand is append-only rollback.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from fabric_ledger import FABRIC_VERSION, FabricLedgerDriver
from ledger_driver import observe_ledger
from address import colocator_key, persist_from_register, unrounded, uses_for
from ledger import Ledger, utc_now
from passkey_placeholder import (
    bind_credential,
    consume_challenge,
    disclaimers,
    issue_challenge,
    unlock_credential,
    _client_data,
)
from uuidv7 import uuid_version, uuidv4, uuidv7
from canary import checksum_id, coupon_sha256
from clone_names import CLONE_NAMES, next_clone_name
from measure_lines import MEASURE_LINES, next_measure_line
from system_id import occupancy_counters
from signed_hash import signed_hash_validation
from software_bom import software_inventory
from config_probe import probe_config, sign_config_change
from hardware_inventory import hardware_inventory
from checklists import ChecklistError, public_checklists, resolve_item, check_key
from vouch import VouchError, check_vouch, command_granted, is_gov_root, join_names

_BALLOT_PROD = Path(__file__).resolve().parents[1] / "ballot-production"
if str(_BALLOT_PROD) not in sys.path:
    sys.path.insert(0, str(_BALLOT_PROD))
_BB = Path(__file__).resolve().parents[1] / "bulletin-board"
if str(_BB) not in sys.path:
    sys.path.insert(0, str(_BB))
from board import MemoryBulletinBoard, observe_board, roll_documents
from opensearch_board import OpenSearchBulletinBoard
_OBS = Path(__file__).resolve().parents[1] / "observability"
if str(_OBS) not in sys.path:
    sys.path.insert(0, str(_OBS))
from gelf import from_env as log_from_env
from observability import from_env as obs_from_env, observe_http
_NOTIFY = Path(__file__).resolve().parents[1] / "notification"
if str(_NOTIFY) not in sys.path:
    sys.path.insert(0, str(_NOTIFY))
from notify import NullNotificationDriver, observe_notify
_ORACLE = Path(__file__).resolve().parents[1] / "oracle"
if str(_ORACLE) not in sys.path:
    sys.path.insert(0, str(_ORACLE))
from oracle import NullOracleDriver, observe_oracle
from demo_oracles import oracle_from_env
_BUS = Path(__file__).resolve().parents[1] / "bus"
if str(_BUS) not in sys.path:
    sys.path.insert(0, str(_BUS))
from bus import NullBusDriver, fanout, from_env as bus_from_env, observe_bus
from layout import (
    layout_ballot,
    layout_style,
    paint_book_pdf,
    paint_book_png,
    paint_overlay_pdf,
    paint_png,
    paint_style_pdf,
    stamp_book,
    style_page_hash,
    style_page_png,
)
from primary_style import contest_visible_to_party
from proofing import proofing_reports
from poison import DEFAULT_KINDS, poison_pack
from print_ipp import MemoryPrintDriver, default_print_driver, observe_print, pdf_sha256
from sheet_sign import (
    ISSUE_KEY_ALG,
    ISSUE_KEY_PLACEHOLDER,
    new_issue_key,
    public_key_raw_hex,
)
from yaml_flow import dump_forest
from shop_package import json_sha256, shop_package

from election_graph import (
    GraphError,
    apply_graph,
    expand_items,
    preflight as preflight_graph,
)
from command_matrix import disposition, query_body as command_matrix_body
from nist_catalog import (
    CONTEST_KINDS,
    GOV_CATALOG_COMMANDS,
    LIST_QUERY,
    LIVE_CATALOG_COMMANDS,
    MEASURE_KINDS,
    apply as apply_nist,
    list_kind as list_nist_kind,
    participation_for,
    validate as validate_nist,
    voter_record_results,
)

# Contract file is the public spec. FastAPI /docs and /redoc must not invent
# a second dialect (no hard-delete, named commands only).
SPEC_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "contracts" / "openapi" / "zte-cqrs.yaml"
)

GOV_SEAT = "gov"
ELECTION_DEF_COMMANDS = frozenset(
    {
        "DefineContest",
        "DefineOption",
        "DefineParty",
        "SoftDeleteContest",
        "SoftDeleteOption",
        "SoftDeleteParty",
        "AssignStyleContest",
        "SoftDeleteStyleContest",
        "PublishBallotDefinition",
        "IssueBallotSheet",
        "GenerateTestDeck",
        "SubmitElectionDefinition",
        *GOV_CATALOG_COMMANDS,
    }
)
HARD_DELETE_NAMES = {
    "HardDelete",
    "HardDeleteVoter",
    "PurgeVoter",
    "EraseVoter",
}
SCOPE_COMMANDS = frozenset(
    {
        "RegisterVoter",
        "SoftDeleteVoter",
        "AssignStyleContest",
        "SoftDeleteStyleContest",
        "PublishBallotDefinition",
        "IssueBallotSheet",
        "GenerateTestDeck",
        "PrintIssuedBatch",
        "LoadCanaryEnvelope",
        "RecordCanaryClaim",
        "RecordVoterParticipation",
        "CheckPhaseItem",
    }
)


def _err(code: str, message: str, status: int) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"@type": "ZTE.Error", "code": code, "message": message},
    )


def _enrich_geocode(body: dict) -> dict:
    voter = body.get("Voter") if isinstance(body.get("Voter"), dict) else {}
    addr = voter.get("ResidenceAddress") if isinstance(voter.get("ResidenceAddress"), dict) else {}
    lat = unrounded(body.get("latitude"))
    lon = unrounded(body.get("longitude"))
    if lat is None:
        lat = unrounded(addr.get("AddressLatitude"))
    if lon is None:
        lon = unrounded(addr.get("AddressLongitude"))
    latlng = body.get("LatLng") if isinstance(body.get("LatLng"), dict) else {}
    if lat is None:
        lat = unrounded(latlng.get("Latitude"))
    if lon is None:
        lon = unrounded(latlng.get("Longitude"))
    key = colocator_key(lat, lon)
    if key and not body.get("colocator"):
        body = {**body, "colocator": key}
    if lat is not None and lon is not None:
        if addr:
            addr = {**addr, "AddressLatitude": lat, "AddressLongitude": lon}
            voter = {**voter, "ResidenceAddress": addr}
            body = {**body, "Voter": voter}
        if not latlng:
            body = {
                **body,
                "LatLng": {
                    "@type": "VRI.LatLng",
                    "Latitude": lat,
                    "Longitude": lon,
                    "Source": body.get("geocode_source") or "clerk",
                },
            }
        if not body.get("geocode_status"):
            body = {**body, "geocode_status": "ok"}
    elif not body.get("geocode_status"):
        body = {**body, "geocode_status": "pending"}
    return body


def _ok_cmd(tx_id: str, extra: dict | None = None) -> dict:
    body = {"accepted": True, "ledger_tx_id": tx_id}
    if extra:
        body.update(extra)
    return body


def _record_expected_config(app: FastAPI, ledger: Ledger, body: dict, idem: str | None) -> dict:
    did = str(body.get("device_id") or "").strip()
    facts = body.get("facts") if isinstance(body.get("facts"), dict) else body
    try:
        row = probe_config(facts, facts, device_id=did, probed_at=utc_now())
    except ValueError as e:
        return _err("bad_config", str(e), 400)
    app.state.config_expected[did] = row["expected"]
    app.state.config_probes[did] = row
    tx = ledger.append_fact(
        "ZTE.ExpectedConfig",
        {
            "@type": "ZTE.ExpectedConfig",
            "device_id": did,
            "facts": row["expected"],
            "expected_sha256": row["expected_sha256"],
        },
    )
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(tx, {"status": "accepted", "probe": row})


def _record_observed_config(app: FastAPI, ledger: Ledger, body: dict, idem: str | None) -> dict:
    did = str(body.get("device_id") or "").strip()
    facts = body.get("facts") if isinstance(body.get("facts"), dict) else body
    expected = app.state.config_expected.get(did) or {}
    try:
        row = probe_config(expected, facts, device_id=did, probed_at=utc_now())
    except ValueError as e:
        return _err("bad_config", str(e), 400)
    app.state.config_probes[did] = row
    tx = ledger.append_fact("ZTE.ConfigProbe", row)
    if idem:
        ledger.remember_idempotency(idem, tx)
    extra = {"status": row["status"], "probe": row}
    if row["status"] == "disagreed":
        extra["code"] = "config_disagreement"
    return _ok_cmd(tx, extra)


def _sign_config_change(
    app: FastAPI, ledger: Ledger, actor: str, body: dict, idem: str | None
) -> dict:
    did = str(body.get("device_id") or "").strip()
    row = app.state.config_probes.get(did)
    if row is None:
        return _err("unknown_probe", did or "missing", 404)
    try:
        out = sign_config_change(
            row,
            actor_key_id=actor,
            decision=str(body.get("decision") or ""),
            signed_at=utc_now(),
        )
    except ValueError as e:
        return _err("sign_off_rejected", str(e), 400)
    app.state.config_probes[did] = out
    if out["status"] == "accepted":
        app.state.config_expected[did] = dict(out.get("expected") or {})
    tx = ledger.append_fact("ZTE.ConfigSignOff", out["sign_off"] | {"device_id": did})
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(tx, {"status": out["status"], "probe": out})


def _check_phase_item(
    app: FastAPI, ledger: Ledger, actor: str, body: dict, idem: str | None
) -> Any:
    overlay = str(body.get("overlay_id") or "product").strip().lower() or "product"
    precinct = str(body.get("precinct_id") or "*").strip() or "*"
    phase_id = str(body.get("phase_id") or "").strip()
    item_id = str(body.get("item_id") or "").strip()
    checked = body.get("checked", True)
    if isinstance(checked, str):
        checked = checked.strip().lower() not in ("0", "false", "no")
    else:
        checked = bool(checked)
    try:
        lists = public_checklists(overlay_id=overlay)
        resolve_item(lists, phase_id, item_id)
    except ChecklistError as e:
        msg = str(e)
        code = "unknown_overlay" if "overlay" in msg else "unknown_item"
        status = 400 if code == "unknown_overlay" else 404
        return _err(code, msg, status)
    fact = {
        "@type": "ZTE.PhaseChecklistCheck",
        "overlay_id": lists["overlay_id"],
        "precinct_id": precinct,
        "phase_id": phase_id,
        "item_id": item_id,
        "checked": checked,
        "actor_key_id": actor,
        "at": utc_now(),
        "why": ledger.current_why(),
    }
    app.state.phase_checks[check_key(lists["overlay_id"], precinct, phase_id, item_id)] = fact
    tx = ledger.append_fact("ZTE.PhaseChecklistCheck", fact)
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(tx, {"checked": checked, "check": fact})


def _oracle_record(ledger: Ledger, voter_id: str) -> dict | None:
    """VRI document the oracles may read. Civil names stay off the response."""
    row = ledger.con.execute(
        """
        SELECT given_name, family_name, precinct_id, vri_json
        FROM voters WHERE id = ? AND valid = TRUE
        """,
        [voter_id],
    ).fetchone()
    if not row:
        return None
    extra = json.loads(row[3] or "{}")
    rec = {
        "given_name": row[0],
        "family_name": row[1],
        "precinct_id": row[2],
        **extra,
    }
    return rec


def create_app(
    db_path: str = ":memory:",
    *,
    fabric_gateway: str | None = None,
    fabric_driver: FabricLedgerDriver | None = None,
    print_driver: MemoryPrintDriver | None = None,
    bulletin: MemoryBulletinBoard | OpenSearchBulletinBoard | None = None,
    observability: Any | None = None,
    log: Any | None = None,
    notification_driver: Any | None = None,
    oracle_driver: Any | None = None,
    bus_driver: Any | None = None,
) -> FastAPI:
    """Harness passes db_path only (DuckDB fake). Uvicorn uses runtime_app()."""
    obs = observability if observability is not None else obs_from_env()
    logsink = log if log is not None else log_from_env()
    ledger = Ledger(db_path)
    driver = fabric_driver
    if driver is None and fabric_gateway:
        driver = FabricLedgerDriver(fabric_gateway, observability=obs)
    elif driver is not None and getattr(driver, "obs", None) is None:
        driver.obs = obs
    if driver is not None:
        driver = observe_ledger(driver, obs)
        ledger.attach_fabric(driver)
        ledger.rebuild_from_fabric()
    ledger.ballot_issue_key = new_issue_key()
    printer = print_driver or MemoryPrintDriver()
    printer = observe_print(printer, obs)
    board = bulletin or MemoryBulletinBoard()
    board = observe_board(board, obs)
    notify = notification_driver or NullNotificationDriver()
    notify = observe_notify(notify, obs)
    oracle = oracle_driver or oracle_from_env() or NullOracleDriver()
    oracle = observe_oracle(oracle, obs)
    bus = bus_driver or NullBusDriver()
    bus = observe_bus(bus, obs)
    app = FastAPI(title="ZTE registration")
    app.state.ledger = ledger
    app.state.print_driver = printer
    app.state.bulletin = board
    app.state.notification = notify
    app.state.oracle = oracle
    app.state.bus = bus
    app.state.observability = obs
    app.state.log = logsink
    app.state.config_expected = {}
    app.state.config_probes = {}
    app.state.phase_checks = {}
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def command_transaction(request, call_next):
        # Table stake: every Command is one transaction. Preflight/apply
        # then commit, or withhold. Nested begin (SubmitElectionDefinition)
        # only commits ink at the outer POST.
        if request.method != "POST" or "/commands/" not in str(request.url.path):
            return await call_next(request)
        ledger.begin_tx()
        try:
            response = await call_next(request)
            if 200 <= response.status_code < 400:
                ledger.commit_tx()
            else:
                ledger.rollback_tx()
            return response
        except Exception:
            ledger.rollback_tx()
            raise

    @app.middleware("http")
    async def stamp_web_client(request, call_next):
        path = str(request.url.path)
        if request.method == "POST" and "/commands/" in path:
            host = request.client.host if request.client else None
            ledger.stamp_web(host, request.headers.get("user-agent"))
        else:
            ledger.stamp_web(None, None)
        try:
            return await call_next(request)
        finally:
            ledger.stamp_web(None, None)

    @app.middleware("http")
    async def no_store_gets(request, call_next):
        # Browser GET cache of ListPending/ListContests would hide new pending rows.
        response = await observe_http(obs, request, call_next, log=logsink)
        if request.method == "GET":
            response.headers["Cache-Control"] = "no-store"
        return response

    def _openapi() -> dict:
        return yaml.safe_load(SPEC_PATH.read_text())

    app.openapi = _openapi

    @app.get("/health")
    def health() -> dict:
        return {
            "ok": True,
            "service": "registration",
            "ledger": "fabric" if ledger.fabric is not None else "duckdb",
            "fabric_version": FABRIC_VERSION if ledger.fabric is not None else None,
            "print": type(getattr(printer, "inner", printer)).__name__,
            "bulletin": type(board).__name__,
            "notification": type(getattr(notify, "inner", notify)).__name__,
            "oracle": type(getattr(oracle, "inner", oracle)).__name__,
            "bus": type(getattr(bus, "inner", bus)).__name__,
            "observability": type(obs).__name__,
        }

    @app.get("/preview/ballot.png")
    def preview_ballot_png(
        printed_code: str | None = Query(default="U-PREVIEW"),
        precinct_id: str | None = Query(default=None),
        party_id: str | None = Query(default=None),
        page: int | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        """Clerk raster of the current election definition. Not a CQRS command.

        Omit page for a stacked book. page=1 is the first letter face.
        """
        if not ledger.seat_for_key(x_zte_actor_key_id):
            return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
        spec = _ballot_spec(
            ledger, printed_code or "U-PREVIEW", precinct_id, party_id=party_id
        )
        book, errors = layout_ballot(spec)
        if errors:
            return _err(
                "layout_rejected",
                "; ".join(e.get("code", "error") for e in errors),
                400,
            )
        book = _maybe_sign_book(ledger, book, printed_code or "U-PREVIEW")
        if page is not None:
            faces = book.get("faces") or []
            if page < 1 or page > len(faces):
                return _err("no_page", "page is a 1-based letter face", 404)
            return Response(content=paint_png(faces[page - 1]), media_type="image/png")
        return Response(content=paint_book_png(book), media_type="image/png")

    @app.get("/preview/ballot.pdf")
    def preview_ballot_pdf(
        printed_code: str | None = Query(default="U-PREVIEW"),
        precinct_id: str | None = Query(default=None),
        party_id: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        """Print-ready letter PDF (one page per face). Not a CQRS command."""
        if not ledger.seat_for_key(x_zte_actor_key_id):
            return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
        spec = _ballot_spec(
            ledger, printed_code or "U-PREVIEW", precinct_id, party_id=party_id
        )
        book, errors = layout_ballot(spec)
        if errors:
            return _err(
                "layout_rejected",
                "; ".join(e.get("code", "error") for e in errors),
                400,
            )
        book = _maybe_sign_book(ledger, book, printed_code or "U-PREVIEW")
        return Response(content=paint_book_pdf(book), media_type="application/pdf")

    @app.get("/preview/ballot-style.pdf")
    def preview_ballot_style_pdf(
        printed_code: str | None = Query(default="U-PREVIEW"),
        precinct_id: str | None = Query(default=None),
        party_id: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        """Shell PDF: no QR. Shop first pass. Not a CQRS command."""
        if not ledger.seat_for_key(x_zte_actor_key_id):
            return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
        spec = _ballot_spec(
            ledger, printed_code or "U-PREVIEW", precinct_id, party_id=party_id
        )
        book, errors = layout_ballot(spec)
        if errors:
            return _err(
                "layout_rejected",
                "; ".join(e.get("code", "error") for e in errors),
                400,
            )
        book = _maybe_sign_book(ledger, book, printed_code or "U-PREVIEW")
        return Response(content=paint_style_pdf(book), media_type="application/pdf")

    @app.get("/preview/ballot-overlay.pdf")
    def preview_ballot_overlay_pdf(
        printed_code: str | None = Query(default="U-PREVIEW"),
        precinct_id: str | None = Query(default=None),
        party_id: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        """Variable-data PDF: QR and U note only. Shop second pass."""
        if not ledger.seat_for_key(x_zte_actor_key_id):
            return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
        spec = _ballot_spec(
            ledger, printed_code or "U-PREVIEW", precinct_id, party_id=party_id
        )
        book, errors = layout_ballot(spec)
        if errors:
            return _err(
                "layout_rejected",
                "; ".join(e.get("code", "error") for e in errors),
                400,
            )
        book = _maybe_sign_book(ledger, book, printed_code or "U-PREVIEW")
        return Response(content=paint_overlay_pdf(book), media_type="application/pdf")

    @app.get("/export/ballot-definition.yaml")
    def export_ballot_definition_yaml(
        precinct_id: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        """YAML forest of the latest published style. Not a CQRS body."""
        if not ledger.seat_for_key(x_zte_actor_key_id):
            return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
        row = _latest_published(ledger, precinct_id)
        if not row:
            return _err("not_published", "PublishBallotDefinition first", 404)
        return Response(content=row["yaml"], media_type="application/yaml")

    @app.get("/export/ballot-definition.json")
    def export_ballot_definition_json(
        precinct_id: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        """JSON shop package of the latest published style. Not vendor BDF."""
        if not ledger.seat_for_key(x_zte_actor_key_id):
            return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
        row = _latest_published(ledger, precinct_id)
        if not row:
            return _err("not_published", "PublishBallotDefinition first", 404)
        pack = shop_package(row)
        return JSONResponse(
            content=pack,
            media_type="application/json",
            headers={"Cache-Control": "no-store"},
        )

    @app.post("/commands/{name}")
    def post_command(name: str, payload: dict[str, Any]) -> Any:
        if name in HARD_DELETE_NAMES:
            return _err(
                "hard_delete_forbidden",
                "Hard erase is a bug. Soft-delete only.",
                400,
            )
        meta = payload.get("meta") or {}
        body = payload.get("body") or {}
        if not isinstance(meta, dict) or not isinstance(body, dict):
            return _err("bad_envelope", "meta and body must be objects", 400)
        idem = meta.get("idempotency_key")
        prior = ledger.idempotent(idem)
        if prior:
            return _ok_cmd(prior)
        actor = meta.get("actor_key_id")
        ledger.stamp_actor(actor)
        ledger.stamp_why(meta.get("why"))
        seat = ledger.seat_for_key(actor)
        if seat:
            cell = disposition(ledger.role_for_key(actor), name)
            if cell == "refuse":
                return _err(
                    "unauthorized_role",
                    f"role cannot issue {name}",
                    403,
                )
            if not command_granted(ledger.key_dict(actor), name):
                return _err(
                    "command_not_granted",
                    f"vouch does not grant {name}",
                    403,
                )
        if name in (
            "RegisterVoter",
            "SoftDeleteVoter",
            "EndorsePending",
            "PublishRollCutoff",
            "EnrollHardwareKey",
            "RevokeHardwareKey",
            "CompensateCommand",
            "FinishPasskeyRegister",
            "DefineContest",
            "DefineOption",
            "DefineParty",
            "DefineReportingUnit",
            "DefineOffice",
            "DefineElectionAdministration",
            "DefinePollingLocation",
            "DefineHeader",
            "DefineCoalition",
            "RecordPartyRegistration",
            "SoftDeleteNistObject",
            "RecordElectionEvent",
            "RecordVoterParticipation",
            "RecordBallotRequestResponse",
            "RecordExpectedConfig",
            "RecordObservedConfig",
            "SignConfigChange",
            "CheckPhaseItem",
            "SoftDeleteContest",
            "SoftDeleteOption",
            "SoftDeleteParty",
            "AssignStyleContest",
            "SubmitElectionDefinition",
            "SoftDeleteStyleContest",
            "PublishBallotDefinition",
            "IssueBallotSheet",
            "GenerateTestDeck",
            "PrintIssuedSheet",
            "PrintIssuedBatch",
            "PrintPoisonBatch",
            "LoadCanaryEnvelope",
            "RecordCanaryClaim",
            "RevealCanary",
            "NoteImageCommitment",
        ):
            if not seat:
                return _err("unknown_actor", "actor_key_id is not an enrolled seat", 401)

        if name in SCOPE_COMMANDS:
            precinct = _command_precinct(ledger, name, body)
            if precinct and not ledger.in_precinct_scope(actor, precinct):
                return _err(
                    "out_of_scope",
                    "this key is not enrolled for that precinct",
                    403,
                )

        if name == "BeginPasskeyChallenge":
            out = issue_challenge(ledger)
            if idem:
                ledger.remember_idempotency(idem, out["challenge"])
            return _ok_cmd(out["challenge"], out)

        if name == "FinishPasskeyRegister":
            cred = body.get("credential_id")
            if not cred:
                return _err("missing_credential", "body.credential_id required", 400)
            try:
                client_data = _client_data(body)
                consume_challenge(ledger, client_data)
            except (ValueError, json.JSONDecodeError) as e:
                return _err("bad_client_data", str(e), 400)
            if client_data.get("type") not in ("webauthn.create", None):
                # Placeholder: browsers send webauthn.create; tests may omit type.
                if client_data.get("type") == "webauthn.get":
                    return _err("wrong_ceremony", "register needs webauthn.create", 400)
            try:
                tx = bind_credential(ledger, cred, actor)
            except Exception:
                return _err("duplicate_credential", "credential_id already bound", 409)
            if idem:
                ledger.remember_idempotency(idem, tx)
            return _ok_cmd(
                tx,
                {
                    "placeholder": True,
                    "disclaimers": disclaimers(),
                    "key_id": actor,
                    "credential_id": cred,
                    "signature_verified": False,
                },
            )

        if name == "FinishPasskeyUnlock":
            cred = body.get("credential_id")
            if not cred:
                return _err("missing_credential", "body.credential_id required", 400)
            try:
                client_data = _client_data(body)
                consume_challenge(ledger, client_data)
            except (ValueError, json.JSONDecodeError) as e:
                return _err("bad_client_data", str(e), 400)
            if client_data.get("type") == "webauthn.create":
                return _err("wrong_ceremony", "unlock needs webauthn.get", 400)
            try:
                key_id = unlock_credential(ledger, cred)
            except KeyError:
                return _err("unknown_passkey", "credential_id is not bound", 401)
            tx = ledger.append_fact(
                "ZTE.PasskeyPlaceholderUnlock",
                {
                    "@type": "ZTE.PasskeyPlaceholderUnlock",
                    "placeholder": True,
                    "disclaimers": disclaimers(),
                    "credential_id": cred,
                    "key_id": key_id,
                    "signature_verified": False,
                },
            )
            if idem:
                ledger.remember_idempotency(idem, tx)
            return _ok_cmd(
                tx,
                {
                    "placeholder": True,
                    "disclaimers": disclaimers(),
                    "actor_key_id": key_id,
                    "credential_id": cred,
                    "signature_verified": False,
                },
            )

        if name == "EnrollHardwareKey":
            actor_row = ledger.key_dict(actor)
            try:
                vouched = check_vouch(actor_row, body)
            except VouchError as e:
                status = 401 if e.code == "unknown_actor" else 403
                if e.code == "missing_field":
                    status = 400
                return _err(e.code, e.message, status)
            kid = vouched["key_id"]
            target_seat = (body.get("seat_id") or "").strip() or seat
            if target_seat != seat and seat != GOV_SEAT:
                return _err(
                    "gov_required",
                    "mapping a card onto another seat needs the government seat",
                    403,
                )
            email = vouched["email"]
            role = vouched["role"]
            scope = vouched["precinct_scope"]
            try:
                ledger.enroll_key(
                    kid,
                    target_seat,
                    precinct_scope=scope,
                    email=email,
                    role=role,
                    vouched_by=vouched["vouched_by"],
                    may_enroll=join_names(vouched["may_enroll"]),
                    may_commands=join_names(vouched["may_commands"]),
                )
            except KeyError:
                return _err("duplicate_key", "key_id already enrolled or revoked", 409)
            attest = body.get("attestation") or {
                "protocol": "named_vouch" if vouched["vouched_by"] else "piv",
                "fips": not bool(vouched["vouched_by"]),
            }
            tx = ledger.append_fact(
                "ZTE.HardwareKeyEnrollment",
                {
                    "@type": "ZTE.HardwareKeyEnrollment",
                    "key_id": kid,
                    "seat_id": target_seat,
                    "role": role,
                    "email": email or None,
                    "precinct_scope": scope,
                    "vouched_by": vouched["vouched_by"],
                    "may_enroll": join_names(vouched["may_enroll"]),
                    "may_commands": join_names(vouched["may_commands"]),
                    "enrolled_at": utc_now(),
                    "attestation": attest,
                },
            )
            if idem:
                ledger.remember_idempotency(idem, tx)
            return _ok_cmd(
                tx,
                {
                    "key_id": kid,
                    "seat_id": target_seat,
                    "role": role,
                    "email": email or None,
                    "precinct_scope": scope,
                    "vouched_by": vouched["vouched_by"],
                    "may_enroll": join_names(vouched["may_enroll"]),
                    "may_commands": join_names(vouched["may_commands"]),
                },
            )

        if name == "RevokeHardwareKey":
            kid = (body.get("key_id") or "").strip()
            reason = (body.get("reason") or "").strip()
            if not kid:
                return _err("missing_field", "body.key_id required", 400)
            if not reason:
                return _err("missing_field", "body.reason required", 400)
            actor_row = ledger.key_dict(actor)
            target = ledger.key_dict(kid)
            if target is None:
                return _err("unknown_key", "key_id is not enrolled", 404)
            if not is_gov_root(actor_row) and target.get("vouched_by") != actor:
                if actor_row and actor_row.get("seat_id") != GOV_SEAT:
                    return _err(
                        "not_your_vouch",
                        "only the voucher or government may revoke this key",
                        403,
                    )
            try:
                info = ledger.revoke_key(kid, actor, reason)
            except KeyError:
                return _err("unknown_key", "key_id is not enrolled", 404)
            tx = ledger.append_fact(
                "ZTE.HardwareKeyRevocation",
                {
                    "@type": "ZTE.HardwareKeyRevocation",
                    "key_id": kid,
                    "seat_id": info["seat_id"],
                    "revoked_by": actor,
                    "revoked_at": utc_now(),
                    "reason": reason,
                    "last_key_for_seat": info["last_key_for_seat"],
                    "already": info["already"],
                },
            )
            if idem:
                ledger.remember_idempotency(idem, tx)
            extra = {
                "key_id": kid,
                "last_key_for_seat": info["last_key_for_seat"],
                "already": info["already"],
            }
            return _ok_cmd(tx, extra)

        if name == "CompensateCommand":
            return _compensate(ledger, body, seat, actor, idem)

        if name == "PublishRollCutoff":
            cutoff_at = body.get("cutoff_at")
            if not cutoff_at:
                return _err("missing_cutoff", "body.cutoff_at required", 400)
            tx = ledger.set_cutoff(cutoff_at)
            if idem:
                ledger.remember_idempotency(idem, tx)
            _publish_bulletin(ledger, board, {"status": "accepted"})
            return _ok_cmd(tx)

        if name == "EndorsePending":
            pid = body.get("proposal_id")
            if not pid:
                return _err("missing_proposal", "body.proposal_id required", 400)
            result = _endorse(ledger, pid, seat, actor, idem)
            _notify_roll_ack(notify, result)
            _publish_bulletin(ledger, board, result)
            return result

        if name == "RegisterVoter":
            return _propose(
                ledger,
                "RegisterVoter",
                body,
                seat,
                actor,
                idem,
                shrink=False,
            )

        if name == "SoftDeleteVoter":
            return _propose(
                ledger,
                "SoftDeleteVoter",
                body,
                seat,
                actor,
                idem,
                shrink=True,
            )

        if name in ELECTION_DEF_COMMANDS:
            return _gov_clerk(ledger, name, body, seat, actor, idem)

        if name in LIVE_CATALOG_COMMANDS:
            msg = validate_nist(name, body)
            if msg:
                code = "missing_field" if "required" in msg else "bad_request"
                return _err(code, msg, 400)
            tx, extra = apply_nist(ledger, name, body, actor)
            if idem:
                ledger.remember_idempotency(idem, tx)
            return _ok_cmd(tx, {"status": "accepted", **extra})

        if name == "PrintIssuedSheet":
            if seat != GOV_SEAT:
                return _err(
                    "gov_required",
                    "election definition needs the government seat",
                    403,
                )
            printed = (body.get("printed_code") or "").strip()
            if not printed:
                return _err("missing_field", "body.printed_code required", 400)
            printer_id = (body.get("printer_id") or "").strip() or "memory"
            try:
                rec = _print_issued(ledger, printer, printed, printer_id)
            except KeyError:
                return _err("unknown_sheet", "IssueBallotSheet first", 404)
            except ValueError as e:
                return _err("print_rejected", str(e), 400)
            except RuntimeError as e:
                return _err("print_failed", str(e), 409)
            if idem:
                ledger.remember_idempotency(idem, rec["ledger_tx_id"])
            return _ok_cmd(rec["ledger_tx_id"], {"status": "accepted", **rec})

        if name == "PrintIssuedBatch":
            if seat != GOV_SEAT:
                return _err(
                    "gov_required",
                    "election definition needs the government seat",
                    403,
                )
            try:
                count = int(body.get("count") or 0)
            except (TypeError, ValueError):
                count = 0
            if count < 1 or count > 50:
                return _err("bad_count", "body.count must be 1..50", 400)
            printer_id = (body.get("printer_id") or "").strip() or "memory"
            precinct_id = (body.get("precinct_id") or "").strip() or "p1"
            sheets = []
            last_tx = ""
            for _ in range(count):
                tx, extra = _apply(
                    ledger, "IssueBallotSheet", {"precinct_id": precinct_id}
                )
                rec = _print_issued(
                    ledger, printer, extra["printed_code"], printer_id
                )
                last_tx = rec["ledger_tx_id"]
                sheets.append(
                    {
                        "printed_code": extra["printed_code"],
                        "payloads": extra["payloads"],
                        "pdf_sha256": rec["pdf_sha256"],
                        "pages": rec["pages"],
                        "printer_id": rec["printer_id"],
                    }
                )
            if idem:
                ledger.remember_idempotency(idem, last_tx)
            return _ok_cmd(
                last_tx,
                {"status": "accepted", "count": count, "sheets": sheets},
            )

        if name == "PrintPoisonBatch":
            if seat != GOV_SEAT:
                return _err(
                    "gov_required",
                    "election definition needs the government seat",
                    403,
                )
            printer_id = (body.get("printer_id") or "").strip() or "memory"
            precinct_id = (body.get("precinct_id") or "").strip() or "p1"
            kinds = body.get("kinds") or list(DEFAULT_KINDS)
            clone = (body.get("clone_printed_code") or "").strip()
            if not clone:
                row = ledger.con.execute(
                    "SELECT printed_code FROM issued_sheets ORDER BY issued_at LIMIT 1"
                ).fetchone()
                clone = row[0] if row else ""
            if "duplicate_u" in kinds and not clone:
                return _err("missing_sheet", "IssueBallotSheet first to clone a U", 404)
            spec_pid = precinct_id if precinct_id != "official-preview" else None
            spec = _ballot_spec(ledger, precinct_id, spec_pid)
            book, errors = layout_style(spec)
            if errors:
                return _err(
                    "layout_failed",
                    "; ".join(e.get("code", "error") for e in errors),
                    400,
                )
            assert book is not None
            key = ledger.ballot_issue_key
            if key is None:
                return _err("no_issue_key", "ballot issue key missing", 409)
            try:
                pack = poison_pack(
                    book, clone_printed=clone, issue_key=key, kinds=kinds
                )
            except ValueError as e:
                return _err("bad_poison", str(e), 400)
            sheets = []
            last_tx = ""
            for item in pack:
                pdf = paint_book_pdf(item["book"])
                try:
                    rec = printer.submit_pdf(
                        printer_id,
                        pdf,
                        job_name=f"zte-poison-{item['kind']}-{item['printed_code'][:8]}",
                    )
                except ValueError as e:
                    return _err("print_rejected", str(e), 400)
                except RuntimeError as e:
                    return _err("print_failed", str(e), 409)
                pid = uuidv7()
                tx = ledger.append_fact(
                    "ZTE.PoisonSheet",
                    {
                        "@type": "ZTE.PoisonSheet",
                        "id": pid,
                        "kind": item["kind"],
                        "printed_code": item["printed_code"],
                        "clone_printed_code": clone or None,
                        "printer_id": rec["printer_id"],
                        "pdf_sha256": rec["pdf_sha256"],
                        "pages": rec["pages"],
                        "lab": True,
                    },
                )
                last_tx = tx
                sheets.append(
                    {
                        "kind": item["kind"],
                        "printed_code": item["printed_code"],
                        "payloads": item["payloads"],
                        "pdf_sha256": rec["pdf_sha256"],
                        "pages": rec["pages"],
                        "printer_id": rec["printer_id"],
                    }
                )
            if idem:
                ledger.remember_idempotency(idem, last_tx)
            return _ok_cmd(
                last_tx,
                {
                    "status": "accepted",
                    "count": len(sheets),
                    "clone_printed_code": clone or None,
                    "sheets": sheets,
                    "note": "lab poison; not issued inventory",
                },
            )

        if name == "LoadCanaryEnvelope":
            return _load_canary_envelope(ledger, bus, body, idem)
        if name == "RecordCanaryClaim":
            return _record_canary_claim(ledger, body, idem)
        if name == "RevealCanary":
            return _reveal_canary(ledger, body, idem)
        if name == "NoteImageCommitment":
            return _note_image_commitment(ledger, oracle, body, idem)
        if name == "RecordExpectedConfig":
            return _record_expected_config(app, ledger, body, idem)
        if name == "RecordObservedConfig":
            return _record_observed_config(app, ledger, body, idem)
        if name == "SignConfigChange":
            return _sign_config_change(app, ledger, actor, body, idem)
        if name == "CheckPhaseItem":
            return _check_phase_item(app, ledger, actor, body, idem)
        if name in ("CommitTestBallot", "RevealTestBallot"):
            return _err(
                "test_ballots_retired",
                "identified test ballots are gone; canaries cover scan and count",
                410,
            )

        return _err("unknown_command", f"no handler for {name}", 404)

    @app.get("/queries/{name}")
    def get_query(
        name: str,
        id: str | None = Query(default=None),
        precinct_id: str | None = Query(default=None),
        printed_code: str | None = Query(default=None),
        party_id: str | None = Query(default=None),
        hour_window_start: str | None = Query(default=None),
        overlay: str | None = Query(default=None),
        x_zte_actor_key_id: str | None = Header(default=None, alias="X-ZTE-Actor-Key-Id"),
    ) -> Any:
        as_of = utc_now()
        if name == "LastNameFrequencies":
            rows = ledger.con.execute(
                """
                SELECT family_name AS lastname, COUNT(*)::INTEGER AS count
                FROM voters WHERE valid = TRUE
                GROUP BY family_name ORDER BY lastname
                """
            ).fetchall()
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.LastNameFrequencyReport",
                    "as_of": as_of,
                    "rows": [{"lastname": r[0], "count": r[1]} for r in rows],
                },
            }
        if name == "FirstNameFrequencies":
            rows = ledger.con.execute(
                """
                SELECT given_name AS firstname, COUNT(*)::INTEGER AS count
                FROM voters WHERE valid = TRUE
                GROUP BY given_name ORDER BY firstname
                """
            ).fetchall()
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.FirstNameFrequencyReport",
                    "as_of": as_of,
                    "rows": [{"firstname": r[0], "count": r[1]} for r in rows],
                },
            }
        if name == "PublicAggregates":
            active = ledger.con.execute(
                "SELECT COUNT(*)::INTEGER FROM voters WHERE valid = TRUE"
            ).fetchone()[0]
            removed = ledger.con.execute(
                "SELECT COUNT(*)::INTEGER FROM voters WHERE valid = FALSE"
            ).fetchone()[0]
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.PublicAggregates",
                    "active_count": active,
                    "removed_count": removed,
                    "cutoff_at": ledger.cutoff_at(),
                },
            }
        if name == "ConfigProbe":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            did = (id or "").strip()
            if not did:
                return _err("missing_id", "id is the device_id", 400)
            row = app.state.config_probes.get(did)
            if row is None:
                return _err("unknown_probe", did, 404)
            return {"as_of": as_of, "body": row}
        if name == "HardwareInventory":
            return {
                "as_of": as_of,
                "body": hardware_inventory(app.state.config_probes),
            }
        if name == "PhaseChecklists":
            try:
                body = public_checklists(
                    overlay_id=overlay,
                    precinct_id=precinct_id or "*",
                    checks=app.state.phase_checks,
                )
            except ChecklistError as e:
                return _err("unknown_overlay", str(e), 400)
            return {"as_of": as_of, "body": body}
        if name == "SystemIdentification":
            rows = ledger.con.execute(
                """
                SELECT id, precinct_id, ballot_style_id, yaml_sha256, published_at
                FROM published_ballot_defs
                ORDER BY published_at DESC, id DESC
                """
            ).fetchall()
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.SystemIdentification",
                    "product": "ZTE",
                    "product_name": "Zero-Trust Election",
                    "service": "registration",
                    "runtime": "python",
                    "ledger": "fabric" if ledger.fabric is not None else "duckdb",
                    "fabric_version": FABRIC_VERSION if ledger.fabric is not None else None,
                    "counters": occupancy_counters(),
                    "style_hashes": [
                        {
                            "id": r[0],
                            "precinct_id": r[1],
                            "ballot_style_id": r[2],
                            "yaml_sha256": r[3],
                            "published_at": r[4],
                        }
                        for r in rows
                    ],
                },
            }
        if name == "SignedHashValidation":
            rows = ledger.con.execute(
                """
                SELECT id, yaml_sha256
                FROM published_ballot_defs
                ORDER BY published_at DESC, id DESC
                """
            ).fetchall()
            styles = [{"id": r[0], "yaml_sha256": r[1]} for r in rows]
            return {
                "as_of": as_of,
                "body": signed_hash_validation(style_hashes=styles),
            }
        if name == "SoftwareInventory":
            return {
                "as_of": as_of,
                "body": software_inventory(
                    runtime="python",
                    ledger="fabric" if ledger.fabric is not None else "duckdb",
                    fabric_version=FABRIC_VERSION if ledger.fabric is not None else None,
                ),
            }
        if name == "MarkThresholdReport":
            knob = json.loads(
                (
                    Path(__file__).resolve().parents[2]
                    / "docs"
                    / "contracts"
                    / "mark-threshold.json"
                ).read_text()
            )
            return {"as_of": as_of, "body": knob}
        if name == "TestDeck":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if not id:
                return _err("missing_id", "id is the deck_id", 400)
            row = ledger.con.execute(
                "SELECT id, precinct_id, pattern, sheets_json, created_at FROM test_decks WHERE id = ?",
                [id],
            ).fetchone()
            if not row:
                return _err("not_found", "no such test deck", 404)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.TestDeck",
                    "deck_id": row[0],
                    "precinct_id": row[1],
                    "pattern": row[2],
                    "sheets": json.loads(row[3]),
                    "created_at": row[4],
                    "scanner_blind": True,
                    "note": "Ordinary issued sheets. Do not tag tests to the scanner.",
                },
            }
        if name == "PersonalStatus":
            if not id:
                return _err("missing_id", "id query required", 400)
            row = ledger.con.execute(
                "SELECT valid, created_at FROM voters WHERE id = ?", [id]
            ).fetchone()
            if not row:
                return _err("not_found", "no such voter", 404)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.PersonalViewAck",
                    "kind": "participation" if row[0] else "provisional",
                    "at": row[1],
                    "note": "registered" if row[0] else "soft-deleted",
                },
            }
        if name == "Eligibility":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if not id:
                return _err("missing_id", "id query required", 400)
            rec = oracle.eligibility(id, record=_oracle_record(ledger, id))
            return {"as_of": as_of, "body": rec}
        if name == "Aliveness":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if not id:
                return _err("missing_id", "id query required", 400)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "VRI.VoterRecordsResponse",
                    "alive": bool(oracle.alive(id, record=_oracle_record(ledger, id))),
                },
            }
        if name == "HardwareKey":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if not id:
                return _err("missing_id", "query id is the key_id", 400)
            packed = ledger.key_dict(id)
            if packed is None:
                return _err("unknown_key", id, 404)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.HardwareKey",
                    **packed,
                },
            }
        if name == "ListHardwareKeys":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.HardwareKeyList",
                    "keys": ledger.list_keys(),
                },
            }
        if name == "AddressUses":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if not id:
                return _err("missing_id", "id is owner, address, colocator, or canonical", 400)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.AddressUses",
                    "id": id,
                    "items": uses_for(ledger, id),
                },
            }
        if name == "RecordHistory":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if not id:
                return _err("missing_id", "id query is the record id", 400)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.RecordHistory",
                    "id": id,
                    "lines": ledger.record_history(id),
                },
            }
        if name == "OfficialVoterRecord":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if not id:
                return _err("missing_id", "id query required", 400)
            row = ledger.con.execute(
                """
                SELECT id, given_name, family_name, precinct_id, valid, created_at, vri_json
                FROM voters WHERE id = ?
                """,
                [id],
            ).fetchone()
            if not row:
                return _err("not_found", "no such voter", 404)
            body = {
                "@type": "ZTE.OfficialVoterRecord",
                "id": row[0],
                "given_name": row[1],
                "family_name": row[2],
                "precinct_id": row[3],
                "valid": row[4],
                "created_at": row[5],
            }
            extra = json.loads(row[6] or "{}")
            for key, val in extra.items():
                if key in ("@type", "voter_id"):
                    continue
                body.setdefault(key, val)
            return {
                "as_of": as_of,
                "body": body,
            }
        if name == "ListVoters":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            rows = ledger.con.execute(
                """
                SELECT id, given_name, family_name, precinct_id, valid, created_at, vri_json
                FROM voters ORDER BY created_at, id
                """
            ).fetchall()
            voters = []
            for row in rows:
                rec = {
                    "@type": "ZTE.OfficialVoterRecord",
                    "id": row[0],
                    "given_name": row[1],
                    "family_name": row[2],
                    "precinct_id": row[3],
                    "valid": bool(row[4]),
                    "created_at": row[5],
                }
                extra = json.loads(row[6] or "{}")
                for key, val in extra.items():
                    if key in ("@type", "voter_id"):
                        continue
                    rec.setdefault(key, val)
                voters.append(rec)
            return {
                "as_of": as_of,
                "body": {"@type": "ZTE.OfficialVoterList", "voters": voters},
            }
        if name == "CommandMatrix":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            return {
                "as_of": as_of,
                "body": command_matrix_body(ledger.endorsement_policy()),
            }
        if name == "ListPendingProposals":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            rows = ledger.con.execute(
                """
                SELECT p.id, p.command_name, p.body_json, p.status, p.created_at,
                       (SELECT COUNT(*)::INTEGER FROM proposal_sigs s
                        WHERE s.proposal_id = p.id)
                FROM proposals p
                WHERE p.status = 'pending'
                ORDER BY p.created_at
                """
            ).fetchall()
            items = []
            for r in rows:
                seats = [
                    x[0]
                    for x in ledger.con.execute(
                        "SELECT seat_id FROM proposal_sigs WHERE proposal_id = ?",
                        [r[0]],
                    ).fetchall()
                ]
                items.append(
                    {
                        "id": r[0],
                        "command_name": r[1],
                        "body": json.loads(r[2]),
                        "status": r[3],
                        "created_at": r[4],
                        "signatures": r[5],
                        "signed_seat_ids": seats,
                        "m": ledger.endorsement_policy()["m"],
                        "n": ledger.endorsement_policy()["n"],
                    }
                )
            return {
                "as_of": as_of,
                "body": {"@type": "ZTE.PendingProposalList", "proposals": items},
            }
        if name == "PrecinctMirror":
            if not precinct_id:
                return _err("missing_precinct", "precinct_id query required", 400)
            cutoff = ledger.cutoff_at()
            table = "mirror_frozen" if cutoff else "voters"
            rows = ledger.con.execute(
                f"""
                SELECT id, given_name, family_name, valid, created_at
                FROM {table} WHERE precinct_id = ?
                """,
                [precinct_id],
            ).fetchall()
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.PrecinctMirror",
                    "precinct_id": precinct_id,
                    "cutoff_at": cutoff,
                    "voters": [
                        {
                            "id": r[0],
                            "given_name": r[1],
                            "family_name": r[2],
                            "valid": r[3],
                            "created_at": r[4],
                        }
                        for r in rows
                    ],
                },
            }
        if name == "ListContests":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.ContestList",
                    "contests": _list_contests(ledger),
                },
            }
        if name in LIST_QUERY:
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            kind = LIST_QUERY[name]
            key = "events" if kind == "election_event" else "items"
            nist_type = (
                "EventLogging.ElectionEventLog"
                if kind == "election_event"
                else f"ZTE.{name}"
            )
            return {
                "as_of": as_of,
                "body": {
                    "@type": nist_type,
                    key: list_nist_kind(ledger, kind),
                },
            }
        if name == "VoterParticipation":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if not id:
                return _err("missing_id", "id query is the voter_id", 400)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.VoterParticipationList",
                    "voter_id": id,
                    "items": participation_for(ledger, id),
                },
            }
        if name == "VoterRecordResults":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            return {
                "as_of": as_of,
                "body": voter_record_results(ledger),
            }
        if name == "ListParties":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.PartyList",
                    "parties": _list_parties(ledger),
                },
            }
        if name == "NextMeasureLine":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            used = _used_measure_lines(ledger)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.MeasureLine",
                    "name": next_measure_line(used),
                    "catalog_size": len(MEASURE_LINES),
                    "used": len(used),
                },
            }
        if name == "BallotIssuePublicKey":
            key = ledger.ballot_issue_key
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.BallotIssueKey",
                    "alg": ISSUE_KEY_ALG,
                    "public_key_hex": public_key_raw_hex(key) if key else "",
                    "placeholder": True,
                    "disclaimers": [ISSUE_KEY_PLACEHOLDER],
                },
            }
        if name == "NextPrintedCode":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            code = uuidv4()
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.PrintedCode",
                    "printed_code": code,
                    "uuid_version": 4,
                },
            }
        if name == "NextCloneName":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            used = _used_clone_names(ledger)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.CloneName",
                    "name": next_clone_name(used),
                    "catalog_size": len(CLONE_NAMES),
                    "used": len(used),
                },
            }
        if name == "ListBallotStyles":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.BallotStyleList",
                    "styles": _list_ballot_styles(ledger, precinct_id),
                },
            }
        if name == "BallotFacePreview":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            spec = _ballot_spec(
                ledger,
                printed_code or "U-PREVIEW",
                precinct_id,
                party_id=party_id,
            )
            book, errors = layout_ballot(spec)
            if errors:
                return _err(
                    "layout_rejected",
                    "; ".join(e.get("code", "error") for e in errors),
                    400,
                )
            book = _maybe_sign_book(ledger, book, printed_code or "U-PREVIEW")
            return {
                "as_of": as_of,
                "body": book,
            }
        if name == "PublishedBallotDefinition":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            row = _latest_published(ledger, precinct_id)
            if not row:
                return _err("not_published", "PublishBallotDefinition first", 404)
            return {"as_of": as_of, "body": row}
        if name == "ListPublishedBallotDefinitions":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            rows = ledger.con.execute(
                """
                SELECT id, precinct_id, ballot_style_id, yaml_sha256, page_count, published_at
                FROM published_ballot_defs
                ORDER BY published_at DESC, id DESC
                """
            ).fetchall()
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.PublishedBallotDefinitionList",
                    "definitions": [
                        {
                            "id": r[0],
                            "precinct_id": r[1],
                            "ballot_style_id": r[2],
                            "yaml_sha256": r[3],
                            "page_count": r[4],
                            "published_at": r[5],
                        }
                        for r in rows
                    ],
                },
            }
        if name == "ListPrinters":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.PrinterList",
                    "printers": printer.list_printers(),
                },
            }
        if name == "ProofingReports":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            published = _latest_published(ledger, precinct_id)
            jobs = []
            for row in ledger.con.execute(
                """
                SELECT body_json FROM facts
                WHERE fact_type = 'ZTE.PrintJob'
                ORDER BY ts DESC
                LIMIT 20
                """
            ).fetchall():
                jobs.append(json.loads(row[0]))
            contests = []
            for c in _list_contests(ledger):
                if not c.get("valid"):
                    continue
                laid = _layout_contest(c)
                if laid:
                    contests.append(laid)
            return {
                "as_of": as_of,
                "body": proofing_reports(
                    published=published,
                    contests=contests,
                    print_jobs=jobs,
                    overlay_u=printed_code,
                ),
            }
        if name == "CanaryEnvelopeStatus":
            if not precinct_id or not hour_window_start:
                return _err(
                    "missing_field",
                    "precinct_id and hour_window_start required",
                    400,
                )
            env = ledger.con.execute(
                """
                SELECT stuffed, remaining FROM canary_envelopes
                WHERE precinct_id = ? AND hour_window_start = ?
                """,
                [precinct_id, hour_window_start],
            ).fetchone()
            if not env:
                return _err("not_found", "no envelope this hour", 404)
            used = env[0] - env[1]
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.CanaryEnvelopeStatus",
                    "precinct_id": precinct_id,
                    "hour_window_start": hour_window_start,
                    "stuffed": env[0],
                    "remaining": env[1],
                    "claimed": used,
                },
            }
        if name == "CanaryPage":
            if not id:
                return _err("missing_id", "id is checksum_id", 400)
            row = ledger.con.execute(
                """
                SELECT checksum_id, revealed_at FROM canary_claims
                WHERE checksum_id = ? AND revealed_at IS NOT NULL
                """,
                [id],
            ).fetchone()
            if not row:
                return _err("not_found", "no public canary page", 404)
            return {
                "as_of": as_of,
                "body": {
                    "@type": "ZTE.CanaryPage",
                    "checksum_id": row[0],
                    "revealed_at": row[1],
                },
            }
        if name == "Compensation":
            if not ledger.seat_for_key(x_zte_actor_key_id):
                return _err("unknown_actor", "official query needs X-ZTE-Actor-Key-Id", 401)
            if id:
                row = ledger.con.execute(
                    """
                    SELECT id, body_json, ts FROM facts
                    WHERE fact_type = 'ZTE.Compensation' AND id = ?
                    """,
                    [id],
                ).fetchone()
                if not row:
                    return _err("not_found", "no such compensation", 404)
                body = json.loads(row[1])
                body["id"] = row[0]
                return {"as_of": as_of, "body": body}
            rows = ledger.con.execute(
                """
                SELECT id, body_json, ts FROM facts
                WHERE fact_type = 'ZTE.Compensation'
                ORDER BY ts DESC, id DESC
                LIMIT 200
                """
            ).fetchall()
            items = []
            for row in rows:
                item = json.loads(row[1])
                item["id"] = row[0]
                items.append(item)
            return {
                "as_of": as_of,
                "body": {"@type": "ZTE.CompensationList", "compensations": items},
            }
        return _err("unknown_query", f"no handler for {name}", 404)

    return app


def _command_precinct(ledger: Ledger, command_name: str, body: dict) -> str | None:
    if command_name == "SoftDeleteVoter":
        rid = (body.get("record_id") or "").strip()
        if not rid:
            return None
        row = ledger.con.execute(
            "SELECT precinct_id FROM voters WHERE id = ?", [rid]
        ).fetchone()
        return row[0] if row else None
    if command_name == "SoftDeleteStyleContest":
        rid = (body.get("record_id") or "").strip()
        if not rid:
            return None
        row = ledger.con.execute(
            "SELECT precinct_id FROM style_contests WHERE id = ?", [rid]
        ).fetchone()
        return row[0] if row else None
    if command_name == "PrintIssuedBatch":
        return (body.get("precinct_id") or "").strip() or "p1"
    if command_name == "IssueBallotSheet":
        return (body.get("precinct_id") or "").strip() or "official-preview"
    pid = (body.get("precinct_id") or "").strip()
    return pid or None


def _compensate(
    ledger: Ledger, body: dict, seat: str, actor: str, idem: str | None
) -> Any:
    """Append-only rollback. One live gov key. Never hard-delete."""
    if seat != GOV_SEAT:
        return _err(
            "gov_required",
            "CompensateCommand needs the government seat",
            403,
        )
    target_id = (body.get("target_id") or "").strip()
    reason = (body.get("reason") or "").strip()
    kind = (body.get("target_kind") or "voter").strip() or "voter"
    if not target_id:
        return _err("missing_field", "body.target_id required", 400)
    if not reason:
        return _err("missing_field", "body.reason required", 400)
    if kind != "voter":
        return _err("bad_target_kind", "this slice compensates voter records", 400)
    row = ledger.con.execute(
        """
        SELECT id, given_name, family_name, precinct_id, valid
        FROM voters WHERE id = ?
        """,
        [target_id],
    ).fetchone()
    if not row:
        return _err("not_found", "target_id is not a voter record", 404)
    already = not bool(row[4])
    if not already:
        ledger.con.execute(
            "UPDATE voters SET valid = FALSE WHERE id = ?", [target_id]
        )
        ledger.append_fact(
            "ZTE.SoftDeleteAttribution",
            {
                "@type": "ZTE.SoftDeleteAttribution",
                "record_id": target_id,
                "valid": False,
                "reason": reason,
                "compensated": True,
            },
        )
    tx = ledger.append_fact(
        "ZTE.Compensation",
        {
            "@type": "ZTE.Compensation",
            "target_id": target_id,
            "target_kind": kind,
            "reason": reason,
            "actor_key_id": actor,
            "precinct_id": row[3],
            "already": already,
        },
    )
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(
        tx,
        {
            "status": "accepted",
            "compensation_id": tx,
            "target_id": target_id,
            "already": already,
        },
    )


def _submit_election_definition(
    ledger: Ledger, body: dict, actor: str, idem: str | None
) -> Any:
    """Preflight the forest, then append every leaf or none."""
    try:
        items = expand_items(body.get("items"))
        preflight_graph(ledger, items)
    except GraphError as e:
        return _err(e.code, e.message, e.status)

    def apply_one(command_name: str, leaf: dict) -> tuple[str, dict]:
        if command_name in GOV_CATALOG_COMMANDS:
            return apply_nist(ledger, command_name, leaf, actor)
        return _apply(ledger, command_name, leaf)

    try:
        tx, extras = apply_graph(ledger, items, apply_one)
    except RuntimeError as e:
        return _err("apply_failed", str(e), 409)
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(
        tx,
        {"status": "accepted", "item_count": len(extras), "items": extras},
    )


def _gov_clerk(
    ledger: Ledger,
    command_name: str,
    body: dict,
    seat: str,
    actor: str,
    idem: str | None,
) -> Any:
    """Election definition is a government clerk task, not pending m-of-n.

    The toxic case is the voter roll. Typesetting Mayor and Measure A is
    boring office work: one gov key, immediately live, still append-only.
    """
    if seat != GOV_SEAT:
        return _err(
            "gov_required",
            "election definition needs the government seat",
            403,
        )
    if command_name == "SubmitElectionDefinition":
        return _submit_election_definition(ledger, body, actor, idem)
    if command_name in GOV_CATALOG_COMMANDS:
        msg = validate_nist(command_name, body)
        if msg:
            code = (
                "bad_kind"
                if "Type must" in msg
                else ("missing_field" if "required" in msg else "bad_request")
            )
            return _err(code, msg, 400)
        tx, extra = apply_nist(ledger, command_name, body, actor)
        if idem:
            ledger.remember_idempotency(idem, tx)
        return _ok_cmd(tx, {"status": "accepted", **extra})
    err = _validate_election_def(ledger, command_name, body)
    if err:
        return err
    try:
        tx, extra = _apply(ledger, command_name, body)
    except RuntimeError as e:
        return _err("apply_failed", str(e), 409)
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(tx, {"status": "accepted", **extra})


def _validate_election_def(ledger: Ledger, command_name: str, body: dict) -> Any:
    if command_name == "DefineContest":
        if body.get("kind") not in CONTEST_KINDS:
            return _err(
                "bad_kind",
                "kind must be a NIST contest class ZTE serves",
                400,
            )
        if body.get("kind") not in MEASURE_KINDS and not (body.get("name") or "").strip():
            return _err("missing_field", "body.name required", 400)
    if command_name == "DefineParty":
        if not (body.get("name") or "").strip():
            return _err("missing_field", "body.name required", 400)
        abbr = (body.get("abbreviation") or body.get("Abbreviation") or "").strip()
        if not abbr:
            return _err("missing_field", "body.abbreviation required", 400)
        taken = ledger.con.execute(
            """
            SELECT id FROM parties
            WHERE valid = TRUE AND lower(abbreviation) = lower(?)
            """,
            [abbr],
        ).fetchone()
        if taken:
            return _err("duplicate_party", "abbreviation already in the catalog", 409)
    if command_name == "DefineOption":
        if not body.get("contest_id"):
            return _err("missing_field", "body.contest_id required", 400)
        seq = body.get("sequence")
        if body.get("write_in"):
            if seq not in (None, []):
                if not isinstance(seq, list):
                    return _err("bad_sequence", "write-in sequence must be empty", 400)
        elif seq in (None, []):
            pass
        elif not isinstance(seq, list) or len(seq) < 2:
            return _err(
                "bad_sequence", "body.sequence needs party and candidate slots when present", 400
            )
        exists = ledger.con.execute(
            "SELECT id FROM contests WHERE id = ? AND valid = TRUE",
            [body["contest_id"]],
        ).fetchone()
        if not exists:
            return _err("no_contest", "contest_id is not an accepted contest", 400)
    if command_name == "AssignStyleContest":
        if not body.get("precinct_id"):
            return _err("missing_field", "body.precinct_id required", 400)
        if not body.get("contest_id"):
            return _err("missing_field", "body.contest_id required", 400)
        exists = ledger.con.execute(
            "SELECT id FROM contests WHERE id = ? AND valid = TRUE",
            [body["contest_id"]],
        ).fetchone()
        if not exists:
            return _err("no_contest", "contest_id is not an accepted contest", 400)
    if command_name in (
        "SoftDeleteContest",
        "SoftDeleteOption",
        "SoftDeleteStyleContest",
        "SoftDeleteParty",
    ) and not body.get("record_id"):
        return _err("missing_field", "body.record_id required", 400)
    if command_name == "IssueBallotSheet":
        source = str(body.get("printed_from") or "precinct").strip().lower()
        if source not in {"precinct", "mail", "bod", "bmd"}:
            return _err(
                "not_paper",
                "printed_from is precinct, mail, bod, or bmd (paper out). Not DRE.",
                400,
            )
        if (body.get("person_id") or body.get("voter_id") or "").strip():
            return _err(
                "join_on_ledger",
                "IssuedSheet must not name a voter; a ledger cannot throttle that join",
                400,
            )
    if command_name == "GenerateTestDeck":
        if body.get("tag_scanner") or body.get("test") is True:
            return _err(
                "scanner_must_stay_blind",
                "GenerateTestDeck issues ordinary sheets. Do not tell the scanner they are tests.",
                400,
            )
        try:
            n = int(body.get("count") or 0)
        except (TypeError, ValueError):
            n = 0
        if n < 1 or n > 50:
            return _err("bad_count", "count is 1 through 50", 400)
        if not (body.get("precinct_id") or "").strip():
            return _err("missing_field", "body.precinct_id required", 400)
    return None


def _propose(
    ledger: Ledger,
    command_name: str,
    body: dict,
    seat: str,
    actor: str,
    idem: str | None,
    shrink: bool,
) -> Any:
    if command_name == "RegisterVoter":
        for field in ("given_name", "family_name", "precinct_id"):
            if not body.get(field):
                return _err("missing_field", f"body.{field} required", 400)
    if command_name == "SoftDeleteVoter" and not body.get("record_id"):
        return _err("missing_field", "body.record_id required", 400)
    pid = uuidv7()
    ledger.con.execute(
        """
        INSERT INTO proposals (id, command_name, body_json, status, created_at)
        VALUES (?, ?, ?, 'pending', ?)
        """,
        [pid, command_name, json.dumps(body), utc_now()],
    )
    ledger.con.execute(
        "INSERT INTO proposal_sigs (proposal_id, seat_id, key_id) VALUES (?, ?, ?)",
        [pid, seat, actor],
    )
    ledger.append_fact(
        "ZTE.PendingProposal",
        {
            "@type": "ZTE.PendingProposal",
            "id": pid,
            "command_name": command_name,
            "status": "pending",
            "signed_seat_ids": [seat],
            "shrink": shrink,
            "body": body,
        },
    )
    ledger.append_fact(
        "ZTE.ProposalEndorsement",
        {
            "@type": "ZTE.ProposalEndorsement",
            "proposal_id": pid,
            "seat_id": seat,
            "key_id": actor,
            "signatures": 1,
        },
    )
    if idem:
        ledger.remember_idempotency(idem, pid)
    return {
        "accepted": True,
        "ledger_tx_id": pid,
        "proposal_id": pid,
        "status": "pending",
        "signatures": 1,
        "m": ledger.endorsement_policy()["m"],
        "n": ledger.endorsement_policy()["n"],
    }


def _load_canary_envelope(
    ledger: Ledger, bus: Any, body: dict, idem: str | None
) -> Any:
    precinct = body.get("precinct_id")
    hour = body.get("hour_window_start")
    slips = body.get("slip_ids") or []
    if not precinct or not hour:
        return _err("missing_field", "body.precinct_id and hour_window_start required", 400)
    if not isinstance(slips, list) or not slips:
        return _err("missing_field", "body.slip_ids must be a non-empty list", 400)
    exists = ledger.con.execute(
        """
        SELECT stuffed FROM canary_envelopes
        WHERE precinct_id = ? AND hour_window_start = ?
        """,
        [precinct, hour],
    ).fetchone()
    if exists:
        return _err("envelope_exists", "this hour is already stuffed; unused slips do not carry", 409)
    n = len(slips)
    ledger.con.execute(
        """
        INSERT INTO canary_envelopes (precinct_id, hour_window_start, stuffed, remaining)
        VALUES (?, ?, ?, ?)
        """,
        [precinct, hour, n, n],
    )
    for sid in slips:
        ledger.con.execute(
            """
            INSERT INTO canary_slips (slip_id, precinct_id, hour_window_start, used)
            VALUES (?, ?, ?, FALSE)
            """,
            [sid, precinct, hour],
        )
    tx = ledger.append_fact(
        "ZTE.CanaryEnvelope",
        {
            "@type": "ZTE.CanaryEnvelope",
            "precinct_id": precinct,
            "hour_window_start": hour,
            "stuffed": n,
        },
    )
    if idem:
        ledger.remember_idempotency(idem, tx)
    fanout(bus, "zte:canary-tokens", {"kind": "hour", "stuffed": n})
    return _ok_cmd(tx, {"stuffed": n, "remaining": n})


def _record_canary_claim(ledger: Ledger, body: dict, idem: str | None) -> Any:
    precinct = body.get("precinct_id")
    hour = body.get("hour_window_start")
    slip_id = body.get("slip_id")
    coupon_c = body.get("coupon_c")
    printed = body.get("printed_code")
    if not all([precinct, hour, slip_id, coupon_c, printed]):
        return _err(
            "missing_field",
            "coupon_c, printed_code, slip_id, precinct_id, hour_window_start required",
            400,
        )
    env = ledger.con.execute(
        """
        SELECT remaining FROM canary_envelopes
        WHERE precinct_id = ? AND hour_window_start = ?
        """,
        [precinct, hour],
    ).fetchone()
    if not env:
        return _err("no_envelope", "LoadCanaryEnvelope first", 409)
    if env[0] < 1:
        return _err("envelope_empty", "this hour is done", 409)
    slip = ledger.con.execute(
        """
        SELECT used FROM canary_slips
        WHERE slip_id = ? AND precinct_id = ? AND hour_window_start = ?
        """,
        [slip_id, precinct, hour],
    ).fetchone()
    if not slip:
        return _err("bad_slip", "slip is not in this hour's envelope", 409)
    if slip[0]:
        return _err("slip_used", "that slip is already claimed", 409)
    c_sha = coupon_sha256(str(coupon_c))
    bind = checksum_id(str(coupon_c), str(printed))
    dup = ledger.con.execute(
        "SELECT id FROM canary_claims WHERE coupon_sha256 = ? OR bind_sha256 = ?",
        [c_sha, bind],
    ).fetchone()
    if dup:
        return _err("coupon_spent", "C is single-use", 409)
    cid = uuidv7()
    now = utc_now()
    ledger.con.execute(
        """
        INSERT INTO canary_claims (
          id, precinct_id, hour_window_start, slip_id, bind_sha256, coupon_sha256,
          claimed_at, revealed_at, checksum_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL)
        """,
        [cid, precinct, hour, slip_id, bind, c_sha, now],
    )
    ledger.con.execute(
        "UPDATE canary_slips SET used = TRUE WHERE slip_id = ?", [slip_id]
    )
    ledger.con.execute(
        """
        UPDATE canary_envelopes SET remaining = remaining - 1
        WHERE precinct_id = ? AND hour_window_start = ?
        """,
        [precinct, hour],
    )
    leftover = body.get("coupon_c")
    leftover_u = body.get("printed_code")
    del leftover, leftover_u
    tx = ledger.append_fact(
        "ZTE.CanaryClaim",
        {
            "@type": "ZTE.CanaryClaim",
            "id": cid,
            "precinct_id": precinct,
            "hour_window_start": hour,
            "slip_id": slip_id,
            "claimed_at": now,
            "commit_sha256": bind,
        },
    )
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(tx, {"claim_id": cid, "bind_sha256": bind})


def _note_image_commitment(
    ledger: Ledger, oracle: Any, body: dict, idem: str | None
) -> Any:
    printed = body.get("printed_code")
    if not printed:
        return _err("missing_field", "body.printed_code required", 400)
    now = utc_now()
    ledger.con.execute(
        """
        INSERT INTO image_commitments (printed_code, committed_at)
        VALUES (?, ?)
        ON CONFLICT (printed_code) DO NOTHING
        """,
        [printed, now],
    )
    tx = ledger.append_fact(
        "ZTE.ImageCommitment",
        {"@type": "ZTE.ImageCommitment", "printed_code": printed, "committed_at": now},
    )
    try:
        oracle.note_printed(printed)
    except Exception:
        pass
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(tx, {"printed_code": printed})


def _reveal_canary(ledger: Ledger, body: dict, idem: str | None) -> Any:
    coupon_c = body.get("coupon_c")
    printed = body.get("printed_code")
    if not coupon_c or not printed:
        return _err("missing_field", "coupon_c and printed_code required", 400)
    bind = checksum_id(str(coupon_c), str(printed))
    c_sha = coupon_sha256(str(coupon_c))
    row = ledger.con.execute(
        """
        SELECT id, bind_sha256, coupon_sha256, revealed_at FROM canary_claims
        WHERE coupon_sha256 = ?
        """,
        [c_sha],
    ).fetchone()
    if not row:
        return _err("no_claim", "no claim for that C", 404)
    if row[1] != bind:
        return _err("bind_mismatch", "C cannot unlock a different sheet", 409)
    if row[3]:
        return _err("already_revealed", "C is single-use", 409)
    committed = ledger.con.execute(
        "SELECT printed_code FROM image_commitments WHERE printed_code = ?",
        [printed],
    ).fetchone()
    if not committed:
        ledger.append_fact(
            "ZTE.EarlyCanaryReveal",
            {
                "@type": "ZTE.EarlyCanaryReveal",
                "claim_id": row[0],
                "at": utc_now(),
            },
        )
        return _err("early_reveal", "image commitment required; no page", 409)
    now = utc_now()
    ledger.con.execute(
        """
        UPDATE canary_claims SET revealed_at = ?, checksum_id = ?
        WHERE id = ?
        """,
        [now, bind, row[0]],
    )
    tx = ledger.append_fact(
        "ZTE.CanaryReveal",
        {
            "@type": "ZTE.CanaryReveal",
            "claim_id": row[0],
            "checksum_id": bind,
            "printed_code": printed,
            "revealed_at": now,
        },
    )
    if idem:
        ledger.remember_idempotency(idem, tx)
    return _ok_cmd(
        tx,
        {
            "checksum_id": bind,
            "printed_code": printed,
            "page": {"@type": "ZTE.CanaryPage", "checksum_id": bind, "revealed_at": now},
        },
    )


def _publish_bulletin(ledger: Ledger, board: Any, result: Any) -> None:
    if not isinstance(result, dict) or result.get("status") != "accepted":
        return
    as_of = utc_now()
    last = ledger.con.execute(
        """
        SELECT family_name AS lastname, COUNT(*)::INTEGER AS count
        FROM voters WHERE valid = TRUE
        GROUP BY family_name ORDER BY lastname
        """
    ).fetchall()
    first = ledger.con.execute(
        """
        SELECT given_name AS firstname, COUNT(*)::INTEGER AS count
        FROM voters WHERE valid = TRUE
        GROUP BY given_name ORDER BY firstname
        """
    ).fetchall()
    active = ledger.con.execute(
        "SELECT COUNT(*)::INTEGER FROM voters WHERE valid = TRUE"
    ).fetchone()[0]
    removed = ledger.con.execute(
        "SELECT COUNT(*)::INTEGER FROM voters WHERE valid = FALSE"
    ).fetchone()[0]
    docs = roll_documents(
        as_of,
        [{"lastname": r[0], "count": r[1]} for r in last],
        [{"firstname": r[0], "count": r[1]} for r in first],
        {
            "active_count": active,
            "removed_count": removed,
            "cutoff_at": ledger.cutoff_at(),
        },
    )
    try:
        for doc in docs:
            board.publish(doc)
    except Exception:
        # Ledger already committed. Missing public copy is DETECTED later, not a rollback.
        return


def _notify_roll_ack(notify: Any, result: Any) -> None:
    """Participation/provisional ACK after pending roll commits. Push failure must not unwind."""
    if isinstance(result, JSONResponse):
        return
    if not isinstance(result, dict) or result.get("status") != "accepted":
        return
    if "voter_id" in result:
        kind = "participation"
        channel = result["voter_id"]
        note = "registered"
    elif "record_id" in result:
        kind = "provisional"
        channel = result["record_id"]
        note = "soft-deleted"
    else:
        return
    try:
        notify.send(
            channel,
            {
                "@type": "ZTE.PersonalViewAck",
                "kind": kind,
                "at": utc_now(),
                "note": note,
            },
        )
    except Exception:
        return


def _endorse(
    ledger: Ledger, pid: str, seat: str, actor: str, idem: str | None
) -> Any:
    row = ledger.con.execute(
        "SELECT command_name, body_json, status FROM proposals WHERE id = ?",
        [pid],
    ).fetchone()
    if not row:
        return _err("not_found", "no such proposal", 404)
    command_name, body_json, status = row
    if status != "pending":
        return _err("not_pending", "proposal already decided", 409)
    try:
        ledger.con.execute(
            "INSERT INTO proposal_sigs (proposal_id, seat_id, key_id) VALUES (?, ?, ?)",
            [pid, seat, actor],
        )
    except Exception:
        return _err("duplicate_seat", "this seat already signed", 409)
    n = ledger.con.execute(
        "SELECT COUNT(*)::INTEGER FROM proposal_sigs WHERE proposal_id = ?",
        [pid],
    ).fetchone()[0]
    ledger.append_fact(
        "ZTE.ProposalEndorsement",
        {
            "@type": "ZTE.ProposalEndorsement",
            "proposal_id": pid,
            "seat_id": seat,
            "key_id": actor,
            "signatures": n,
        },
    )
    policy = ledger.endorsement_policy()
    if n < policy["m"]:
        if idem:
            ledger.remember_idempotency(idem, pid)
        return {
            "accepted": True,
            "ledger_tx_id": pid,
            "proposal_id": pid,
            "status": "pending",
            "signatures": n,
            "m": policy["m"],
            "n": policy["n"],
        }
    body = json.loads(body_json)
    try:
        tx, extra = _apply(ledger, command_name, body)
    except RuntimeError as e:
        return _err("apply_failed", str(e), 409)
    ledger.con.execute(
        "UPDATE proposals SET status = 'accepted' WHERE id = ?", [pid]
    )
    if idem:
        ledger.remember_idempotency(idem, tx)
    out = {
        "accepted": True,
        "ledger_tx_id": tx,
        "proposal_id": pid,
        "status": "accepted",
        "signatures": n,
        "m": policy["m"],
        "n": policy["n"],
    }
    out.update(extra)
    return out


def _apply(ledger: Ledger, command_name: str, body: dict) -> tuple[str, dict]:
    if command_name == "RegisterVoter":
        vid = uuidv7()
        now = utc_now()
        body = _enrich_geocode(dict(body))
        ledger.con.execute(
            """
            INSERT INTO voters (id, given_name, family_name, precinct_id, valid, created_at, vri_json)
            VALUES (?, ?, ?, ?, TRUE, ?, ?)
            """,
            [
                vid,
                body["given_name"],
                body["family_name"],
                body["precinct_id"],
                now,
                json.dumps(body),
            ],
        )
        tx = ledger.append_fact(
            "ZTE.RegisterVoter",
            {"@type": "ZTE.RegisterVoter", "voter_id": vid, **body},
        )
        persist_from_register(ledger, vid, body)
        return tx, {"voter_id": vid}
    if command_name == "SoftDeleteVoter":
        rid = body["record_id"]
        ledger.con.execute(
            "UPDATE voters SET valid = FALSE WHERE id = ?", [rid]
        )
        tx = ledger.append_fact(
            "ZTE.SoftDeleteAttribution",
            {
                "@type": "ZTE.SoftDeleteAttribution",
                "record_id": rid,
                "valid": False,
                "attributed_key_id": body.get("attributed_key_id") or "endorsed",
                "at": utc_now(),
                "reason": body.get("reason") or "soft-delete",
            },
        )
        return tx, {"record_id": rid}
    if command_name == "DefineContest":
        cid = (body.get("id") or "").strip() or uuidv7()
        now = utc_now()
        vote_for = int(body.get("vote_for") or 1)
        keep = body.get("keep_together")
        if keep is None:
            keep = True
        col_break = bool(body.get("column_break"))
        name = (body.get("name") or "").strip()
        if not name and body.get("kind") in MEASURE_KINDS:
            name = next_measure_line(_used_measure_lines(ledger))
            body = {**body, "name": name}
        if body.get("VotesAllowed") is not None:
            vote_for = int(body["VotesAllowed"])
        err = {
            k: body[k]
            for k in (
                "VoteVariation",
                "VotesAllowed",
                "NumberElected",
                "NumberRunoff",
                "HasRotation",
                "ElectionDistrictId",
                "SequenceOrder",
                "OtherVoteVariation",
                "OfficeIds",
                "PrimaryPartyIds",
                "section",
                "jurisdiction",
            )
            if k in body and body[k] is not None
        }
        ledger.con.execute(
            """
            INSERT INTO contests (
              id, name, kind, vote_for, write_in, break_before, keep_together,
              column_break, group_label, divider_after, valid, created_at, err_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, ?, ?)
            """,
            [
                cid,
                name,
                body["kind"],
                vote_for,
                bool(body.get("write_in")),
                bool(body.get("break_before")),
                bool(keep),
                col_break,
                body.get("group") or None,
                bool(body.get("divider_after")),
                now,
                json.dumps(err) if err else None,
            ],
        )
        tx = ledger.append_fact(
            "ZTE.DefineContest",
            {"@type": "ZTE.DefineContest", "contest_id": cid, **body},
        )
        return tx, {"contest_id": cid, "name": name}
    if command_name == "DefineOption":
        contest_id = body["contest_id"]
        row = ledger.con.execute(
            "SELECT id FROM contests WHERE id = ? AND valid = TRUE", [contest_id]
        ).fetchone()
        if not row:
            raise RuntimeError("no such contest")
        name = (body.get("name") or "").strip()
        if not name:
            name = next_clone_name(_used_clone_names(ledger))
            body = {**body, "name": name}
        oid = (body.get("id") or "").strip() or uuidv7()
        now = utc_now()
        ledger.con.execute(
            """
            INSERT INTO contest_options
              (id, contest_id, name, party_id, sequence_json, valid, created_at, party)
            VALUES (?, ?, ?, ?, ?, TRUE, ?, ?)
            """,
            [
                oid,
                contest_id,
                name,
                body.get("party_id"),
                json.dumps(body.get("sequence") or []),
                now,
                (body.get("party") or "").strip() or None,
            ],
        )
        tx = ledger.append_fact(
            "ZTE.DefineOption",
            {"@type": "ZTE.DefineOption", "option_id": oid, **body},
        )
        return tx, {"option_id": oid, "name": name}
    if command_name == "DefineParty":
        pid = (body.get("id") or "").strip() or uuidv7()
        now = utc_now()
        abbr = (body.get("abbreviation") or body.get("Abbreviation") or "").strip()
        name = (body.get("name") or "").strip()
        nist = {
            k: body[k]
            for k in ("Color", "LogoUri", "ExternalIdentifier")
            if k in body and body[k] is not None
        }
        ledger.con.execute(
            """
            INSERT INTO parties (id, abbreviation, name, valid, created_at, nist_json)
            VALUES (?, ?, ?, TRUE, ?, ?)
            """,
            [pid, abbr, name, now, json.dumps(nist) if nist else None],
        )
        tx = ledger.append_fact(
            "ZTE.DefineParty",
            {
                "@type": "ZTE.DefineParty",
                "party_id": pid,
                "abbreviation": abbr,
                "name": name,
                **body,
            },
        )
        return tx, {"party_id": pid, "abbreviation": abbr, "name": name}
    if command_name == "SoftDeleteContest":
        rid = body["record_id"]
        ledger.con.execute("UPDATE contests SET valid = FALSE WHERE id = ?", [rid])
        tx = ledger.append_fact(
            "ZTE.SoftDeleteAttribution",
            {
                "@type": "ZTE.SoftDeleteAttribution",
                "record_id": rid,
                "kind": "contest",
                "valid": False,
                "at": utc_now(),
            },
        )
        return tx, {"record_id": rid}
    if command_name == "SoftDeleteOption":
        rid = body["record_id"]
        ledger.con.execute(
            "UPDATE contest_options SET valid = FALSE WHERE id = ?", [rid]
        )
        tx = ledger.append_fact(
            "ZTE.SoftDeleteAttribution",
            {
                "@type": "ZTE.SoftDeleteAttribution",
                "record_id": rid,
                "kind": "option",
                "valid": False,
                "at": utc_now(),
            },
        )
        return tx, {"record_id": rid}
    if command_name == "SoftDeleteParty":
        rid = body["record_id"]
        ledger.con.execute("UPDATE parties SET valid = FALSE WHERE id = ?", [rid])
        tx = ledger.append_fact(
            "ZTE.SoftDeleteAttribution",
            {
                "@type": "ZTE.SoftDeleteAttribution",
                "record_id": rid,
                "kind": "party",
                "valid": False,
                "at": utc_now(),
            },
        )
        return tx, {"record_id": rid}
    if command_name == "AssignStyleContest":
        precinct_id = body["precinct_id"]
        contest_id = body["contest_id"]
        hints = (
            _optional_bool(body, "break_before"),
            _optional_bool(body, "keep_together"),
            _optional_bool(body, "column_break"),
            body.get("group") if "group" in body else None,
            _optional_bool(body, "divider_after"),
            _optional_int(body, "rotation_index"),
            (str(body["split_of"]).strip() or None) if "split_of" in body else None,
        )
        existing = ledger.con.execute(
            """
            SELECT id FROM style_contests
            WHERE precinct_id = ? AND contest_id = ? AND valid = TRUE
            """,
            [precinct_id, contest_id],
        ).fetchone()
        now = utc_now()
        if existing:
            sid = existing[0]
            ledger.con.execute(
                """
                UPDATE style_contests
                SET break_before = ?, keep_together = ?, column_break = ?,
                    group_label = ?, divider_after = ?, rotation_index = ?,
                    split_of = ?
                WHERE id = ?
                """,
                [*hints, sid],
            )
        else:
            sid = uuidv7()
            ledger.con.execute(
                """
                INSERT INTO style_contests (
                  id, precinct_id, contest_id, break_before, keep_together,
                  column_break, group_label, divider_after, rotation_index,
                  split_of, valid, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, ?)
                """,
                [sid, precinct_id, contest_id, *hints, now],
            )
        tx = ledger.append_fact(
            "ZTE.AssignStyleContest",
            {
                "@type": "ZTE.AssignStyleContest",
                "assignment_id": sid,
                **body,
            },
        )
        return tx, {"assignment_id": sid, "precinct_id": precinct_id}
    if command_name == "SoftDeleteStyleContest":
        rid = body["record_id"]
        ledger.con.execute(
            "UPDATE style_contests SET valid = FALSE WHERE id = ?", [rid]
        )
        tx = ledger.append_fact(
            "ZTE.SoftDeleteAttribution",
            {
                "@type": "ZTE.SoftDeleteAttribution",
                "record_id": rid,
                "kind": "style_contest",
                "valid": False,
                "at": utc_now(),
            },
        )
        return tx, {"record_id": rid}
    if command_name == "PublishBallotDefinition":
        precinct_id = (body.get("precinct_id") or "").strip() or "official-preview"
        spec = _ballot_spec(
            ledger,
            precinct_id,
            precinct_id if precinct_id != "official-preview" else None,
            party_id=body.get("party_id"),
        )
        book, errors = layout_style(spec)
        if errors:
            raise RuntimeError("; ".join(e.get("code", "error") for e in errors))
        assert book is not None
        yaml_text = dump_forest([book])
        yaml_sha = hashlib.sha256(yaml_text.encode()).hexdigest()
        style_hashes = [style_page_hash(f) for f in book["faces"]]
        png_hashes = [
            hashlib.sha256(style_page_png(f)).hexdigest() for f in book["faces"]
        ]
        did = uuidv7()
        now = utc_now()
        ledger.con.execute(
            """
            INSERT INTO published_ballot_defs (
              id, precinct_id, ballot_style_id, book_json, yaml_text,
              yaml_sha256, page_count, published_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                did,
                precinct_id,
                book["ballot_style_id"],
                json.dumps(book),
                yaml_text,
                yaml_sha,
                book["page_count"],
                now,
            ],
        )
        tx = ledger.append_fact(
            "ZTE.PublishedBallotDefinition",
            {
                "@type": "ZTE.PublishedBallotDefinition",
                "id": did,
                "precinct_id": precinct_id,
                "ballot_style_id": book["ballot_style_id"],
                "page_count": book["page_count"],
                "yaml_sha256": yaml_sha,
                "style_page_sha256": png_hashes,
                "style_geometry_sha256": style_hashes,
                "yaml_text": yaml_text,
                "book": book,
                "BallotFormat": body.get("BallotFormat"),
            },
        )
        return tx, {
            "definition_id": did,
            "precinct_id": precinct_id,
            "page_count": book["page_count"],
            "yaml_sha256": yaml_sha,
            "json_sha256": json_sha256(book),
        }
    if command_name == "IssueBallotSheet":
        key = ledger.ballot_issue_key
        if key is None:
            raise RuntimeError("no ballot issue key")
        precinct_id = (body.get("precinct_id") or "").strip() or "official-preview"
        spec_pid = precinct_id if precinct_id != "official-preview" else None
        spec = _ballot_spec(
            ledger, precinct_id, spec_pid, party_id=body.get("party_id")
        )
        book, errors = layout_style(spec)
        if errors:
            raise RuntimeError("; ".join(e.get("code", "error") for e in errors))
        assert book is not None
        printed = uuidv4()
        stamped = stamp_book(book, printed, issue_key=key)
        payloads = [
            face["barcode"]["payload"]
            for face in stamped["faces"]
        ]
        iid = uuidv7()
        now = utc_now()
        if (body.get("person_id") or body.get("voter_id") or "").strip():
            raise RuntimeError("IssuedSheet must not name a voter")
        printed_from = str(body.get("printed_from") or "precinct").strip().lower() or "precinct"
        ledger.con.execute(
            """
            INSERT INTO issued_sheets (
              id, precinct_id, printed_code, ballot_style_id, payloads_json,
              page_count, issued_at, printed_from
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                iid,
                precinct_id,
                printed,
                stamped["ballot_style_id"],
                json.dumps(payloads),
                stamped["page_count"],
                now,
                printed_from,
            ],
        )
        tx = ledger.append_fact(
            "ZTE.IssuedSheet",
            {
                "@type": "ZTE.IssuedSheet",
                "id": iid,
                "printed_code": printed,
                "precinct_id": precinct_id,
                "ballot_style_id": stamped["ballot_style_id"],
                "page_count": stamped["page_count"],
                "payloads": payloads,
                "printed_from": printed_from,
            },
        )
        return tx, {
            "issue_id": iid,
            "printed_code": printed,
            "uuid_version": 4,
            "payloads": payloads,
            "page_count": stamped["page_count"],
            "signature_alg": ISSUE_KEY_ALG,
            "placeholder": True,
            "printed_from": printed_from,
        }
    if command_name == "GenerateTestDeck":
        precinct_id = (body.get("precinct_id") or "").strip()
        n = int(body.get("count") or 0)
        pattern = str(body.get("pattern") or "zero").strip() or "zero"
        sheets = []
        last_tx = ""
        for _ in range(n):
            last_tx, extra = _apply(
                ledger,
                "IssueBallotSheet",
                {"precinct_id": precinct_id, "printed_from": "precinct"},
            )
            sheets.append(
                {
                    "issue_id": extra["issue_id"],
                    "printed_code": extra["printed_code"],
                    "printed_from": extra["printed_from"],
                }
            )
        deck_id = uuidv7()
        now = utc_now()
        ledger.con.execute(
            """
            INSERT INTO test_decks (id, precinct_id, pattern, sheets_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            [deck_id, precinct_id, pattern, json.dumps(sheets), now],
        )
        last_tx = ledger.append_fact(
            "ZTE.TestDeck",
            {
                "@type": "ZTE.TestDeck",
                "id": deck_id,
                "precinct_id": precinct_id,
                "pattern": pattern,
                "count": n,
                "scanner_blind": True,
                "printed_codes": [s["printed_code"] for s in sheets],
            },
        )
        return last_tx, {
            "deck_id": deck_id,
            "precinct_id": precinct_id,
            "pattern": pattern,
            "count": n,
            "scanner_blind": True,
            "sheets": sheets,
        }
    raise RuntimeError(f"cannot apply {command_name}")


def _stamped_issued(ledger: Ledger, printed: str) -> dict:
    row = ledger.con.execute(
        """
        SELECT precinct_id FROM issued_sheets WHERE printed_code = ?
        """,
        [printed],
    ).fetchone()
    if not row:
        raise KeyError(printed)
    precinct_id = row[0]
    spec_pid = precinct_id if precinct_id != "official-preview" else None
    spec = _ballot_spec(ledger, printed, spec_pid)
    book, errors = layout_style(spec)
    if errors:
        raise RuntimeError("; ".join(e.get("code", "error") for e in errors))
    assert book is not None
    key = ledger.ballot_issue_key
    if key is None:
        raise RuntimeError("no ballot issue key")
    return stamp_book(book, printed, issue_key=key)


def _print_issued(
    ledger: Ledger, printer: MemoryPrintDriver, printed: str, printer_id: str
) -> dict:
    stamped = _stamped_issued(ledger, printed)
    pdf = paint_book_pdf(stamped)
    rec = printer.submit_pdf(printer_id, pdf, job_name=f"zte-{printed[:8]}")
    tx = ledger.append_fact(
        "ZTE.PrintJob",
        {
            "@type": "ZTE.PrintJob",
            "printed_code": printed,
            "printer_id": rec["printer_id"],
            "pdf_sha256": rec["pdf_sha256"],
            "pages": rec["pages"],
            "job_id": rec["job_id"],
        },
    )
    rec["ledger_tx_id"] = tx
    rec["printed_code"] = printed
    rec["pdf_sha256"] = rec.get("pdf_sha256") or pdf_sha256(pdf)
    return rec


def _list_parties(ledger: Ledger) -> list[dict]:
    rows = ledger.con.execute(
        """
        SELECT id, abbreviation, name, valid, created_at, nist_json
        FROM parties ORDER BY created_at
        """
    ).fetchall()
    out = []
    for r in rows:
        extra = json.loads(r[5] or "{}")
        out.append(
            {
                "id": r[0],
                "abbreviation": r[1],
                "name": r[2],
                "valid": r[3],
                "created_at": r[4],
                **extra,
            }
        )
    return out


def _list_contests(ledger: Ledger) -> list[dict]:
    contests = []
    rows = ledger.con.execute(
        """
        SELECT id, name, kind, vote_for, write_in, break_before, keep_together,
               group_label, divider_after, valid, created_at, err_json, column_break
        FROM contests ORDER BY created_at
        """
    ).fetchall()
    for r in rows:
        opts = ledger.con.execute(
            """
            SELECT id, name, party_id, sequence_json, valid, party
            FROM contest_options WHERE contest_id = ? ORDER BY created_at
            """,
            [r[0]],
        ).fetchall()
        extra = json.loads(r[11] or "{}")
        contests.append(
            {
                "id": r[0],
                "name": r[1],
                "kind": r[2],
                "vote_for": r[3],
                "write_in": bool(r[4]),
                "break_before": bool(r[5]),
                "keep_together": bool(r[6]),
                "group": r[7],
                "divider_after": bool(r[8]),
                "valid": r[9],
                "created_at": r[10],
                "column_break": bool(r[12]),
                **extra,
                "options": [
                    {
                        "id": o[0],
                        "name": o[1],
                        "party_id": o[2],
                        "sequence": json.loads(o[3]),
                        "valid": o[4],
                        "party": o[5],
                    }
                    for o in opts
                ],
            }
        )
    return contests


def _used_clone_names(ledger: Ledger) -> set[str]:
    rows = ledger.con.execute(
        "SELECT name FROM contest_options WHERE valid = TRUE"
    ).fetchall()
    return {r[0] for r in rows if r[0]}


def _used_measure_lines(ledger: Ledger) -> set[str]:
    rows = ledger.con.execute(
        """
        SELECT name FROM contests
        WHERE valid = TRUE AND kind IN ('initiative', 'proposition')
        """
    ).fetchall()
    return {r[0] for r in rows if r[0]}


def _maybe_sign_book(ledger: Ledger, book: dict, printed: str) -> dict:
    """UUID-shaped U gets a jurisdiction QR signature. Preview labels stay raw."""
    if uuid_version(printed) == 4 and ledger.ballot_issue_key is not None:
        return stamp_book(book, printed, issue_key=ledger.ballot_issue_key)
    return book


def _optional_bool(body: dict, key: str) -> bool | None:
    if key not in body:
        return None
    return bool(body[key])


def _optional_int(body: dict, key: str) -> int | None:
    if key not in body or body[key] is None or body[key] == "":
        return None
    return int(body[key])


def _merged_hint(override, catalog):
    if override is None:
        return catalog
    return override


def _layout_contest(c: dict, over: dict | None = None) -> dict | None:
    options = []
    for o in c["options"]:
        if not o["valid"]:
            continue
        options.append(
            {
                "id": o["id"],
                "name": o["name"],
                "party_id": o["party_id"],
                "sequence": o["sequence"],
                "party": o.get("party"),
            }
        )
    if not options and not c.get("write_in"):
        return None
    over = over or {}
    rot = over.get("rotation_index")
    if rot and options:
        n = int(rot) % len(options)
        if n:
            options = options[n:] + options[:n]
    return {
        "id": c["id"],
        "name": c["name"],
        "kind": c["kind"],
        "vote_for": c.get("vote_for") or 1,
        "write_in": c.get("write_in"),
        "break_before": _merged_hint(over.get("break_before"), c.get("break_before")),
        "keep_together": _merged_hint(
            over.get("keep_together"), c.get("keep_together")
        ),
        "column_break": _merged_hint(
            over.get("column_break"), c.get("column_break")
        ),
        "group": _merged_hint(over.get("group"), c.get("group")),
        "section": c.get("section"),
        "jurisdiction": c.get("jurisdiction"),
        "divider_after": _merged_hint(over.get("divider_after"), c.get("divider_after")),
        "rotation_index": int(rot or 0),
        "split_of": over.get("split_of") or None,
        "VoteVariation": c.get("VoteVariation") or "n-of-m",
        "options": options,
    }


def _style_assignments(ledger: Ledger, precinct_id: str) -> list[dict]:
    rows = ledger.con.execute(
        """
        SELECT id, contest_id, break_before, keep_together, group_label,
               divider_after, column_break, rotation_index, split_of
        FROM style_contests
        WHERE precinct_id = ? AND valid = TRUE
        ORDER BY created_at
        """,
        [precinct_id],
    ).fetchall()
    return [
        {
            "id": r[0],
            "contest_id": r[1],
            "break_before": r[2],
            "keep_together": r[3],
            "group": r[4],
            "divider_after": r[5],
            "column_break": r[6],
            "rotation_index": r[7] or 0,
            "split_of": r[8],
        }
        for r in rows
    ]


def _list_ballot_styles(ledger: Ledger, precinct_id: str | None) -> list[dict]:
    if precinct_id:
        precincts = [precinct_id]
    else:
        rows = ledger.con.execute(
            """
            SELECT DISTINCT precinct_id FROM style_contests
            WHERE valid = TRUE ORDER BY precinct_id
            """
        ).fetchall()
        precincts = [r[0] for r in rows]
    return [
        {
            "precinct_id": pid,
            "ballot_style_id": pid,
            "assignments": (assigns := _style_assignments(ledger, pid)),
            "split_of": next((a.get("split_of") for a in assigns if a.get("split_of")), None),
        }
        for pid in precincts
    ]


def _latest_published(ledger: Ledger, precinct_id: str | None) -> dict | None:
    if precinct_id:
        row = ledger.con.execute(
            """
            SELECT id, precinct_id, ballot_style_id, book_json, yaml_text,
                   yaml_sha256, page_count, published_at
            FROM published_ballot_defs
            WHERE precinct_id = ?
            ORDER BY published_at DESC, id DESC
            LIMIT 1
            """,
            [precinct_id],
        ).fetchone()
    else:
        row = ledger.con.execute(
            """
            SELECT id, precinct_id, ballot_style_id, book_json, yaml_text,
                   yaml_sha256, page_count, published_at
            FROM published_ballot_defs
            ORDER BY published_at DESC, id DESC
            LIMIT 1
            """
        ).fetchone()
    if not row:
        return None
    book = json.loads(row[3])
    return {
        "@type": "ZTE.PublishedBallotDefinition",
        "id": row[0],
        "precinct_id": row[1],
        "ballot_style_id": row[2],
        "book": book,
        "yaml": row[4],
        "yaml_sha256": row[5],
        "json_sha256": json_sha256(book),
        "page_count": row[6],
        "published_at": row[7],
        "template": True,
    }


def _ballot_spec(
    ledger: Ledger,
    printed_code: str,
    precinct_id: str | None = None,
    party_id: str | None = None,
) -> dict:
    catalog = [c for c in _list_contests(ledger) if c["valid"]]
    by_id = {c["id"]: c for c in catalog}
    party_glyph: dict[str, str] = {}
    contests: list[dict] = []
    assigned = _style_assignments(ledger, precinct_id) if precinct_id else []
    if assigned:
        source = []
        for row in assigned:
            c = by_id.get(row["contest_id"])
            if not c:
                continue
            if not contest_visible_to_party(c, party_id):
                continue
            laid = _layout_contest(c, row)
            if laid:
                source.append(laid)
        contests = source
        style_id = precinct_id
        title = "Official ballot"
    else:
        for c in catalog:
            if not contest_visible_to_party(c, party_id):
                continue
            laid = _layout_contest(c)
            if laid:
                contests.append(laid)
        style_id = precinct_id or "official-preview"
        title = "Official ballot"
    for laid in contests:
        for o in laid["options"]:
            seq = o["sequence"]
            if o["party_id"] and seq:
                party_glyph.setdefault(o["party_id"], seq[0])
    identity = {
        "instrument": "Official ballot",
        "jurisdiction": "",
        "election": "",
        "title": title,
    }
    pid = str(precinct_id or "")
    if pid.startswith("lane-"):
        identity["jurisdiction"] = "Lane County"
        identity["election"] = "November 3, 2026 General Election"
    return {
        "ballot_style_id": style_id,
        "printed_code": printed_code,
        "title": title,
        "instrument": identity["instrument"],
        "jurisdiction": identity["jurisdiction"],
        "election": identity["election"],
        "party_glyph": party_glyph,
        "contests": contests,
    }


def runtime_app() -> FastAPI:
    """Uvicorn entry: Fabric ink, DuckDB working set. Tests call create_app."""
    db_path = os.environ.get("ZTE_DUCKDB", ":memory:")
    backend = os.environ.get("ZTE_LEDGER", "fabric")
    os_url = os.environ.get("ZTE_OPENSEARCH_URL", "").strip()
    bulletin = OpenSearchBulletinBoard(os_url) if os_url else MemoryBulletinBoard()
    if backend == "fabric":
        gw = os.environ.get("ZTE_FABRIC_GATEWAY", "http://127.0.0.1:7474")
        return create_app(
            db_path,
            fabric_gateway=gw,
            print_driver=default_print_driver(),
            bulletin=bulletin,
            bus_driver=bus_from_env(),
        )
    return create_app(
        db_path,
        print_driver=default_print_driver(),
        bulletin=bulletin,
        bus_driver=bus_from_env(),
    )


app = runtime_app()
