"""One Submit for a forest of election-definition objects.

Why: the clerk UI is HTTP-stateless. Call 1, call 2, call 3 leaves a
partial graph on the ledger when call 3 fails or the laptop closes.
A ledger cannot quietly unwrite. Preflight every item against the live
facts plus this payload, then append all of them or none.
"""

from __future__ import annotations

from typing import Any, Callable

from nist_catalog import (
    CONTEST_KINDS,
    GOV_CATALOG_COMMANDS,
    MEASURE_KINDS,
    ensure_table,
    validate as validate_nist,
)
from uuidv7 import uuidv7

GRAPH_COMMANDS = frozenset(
    {
        "DefineContest",
        "DefineOption",
        "DefineParty",
        "AssignStyleContest",
        "DefineReportingUnit",
        "DefineOffice",
        "DefineElectionAdministration",
        "DefinePollingLocation",
        "DefineHeader",
        "DefineCoalition",
    }
)

ApplyFn = Callable[[str, dict], tuple[str, dict]]


class GraphError(Exception):
    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def expand_items(raw: Any) -> list[tuple[str, dict]]:
    if not isinstance(raw, list) or not raw:
        raise GraphError("missing_field", "body.items required")
    out: list[tuple[str, dict]] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise GraphError("bad_item", f"items[{i}] must be an object")
        command = (item.get("command") or "").strip()
        if command not in GRAPH_COMMANDS:
            raise GraphError(
                "unknown_graph_command",
                f"items[{i}].command is not a definition leaf",
            )
        body = dict(item.get("body") or {})
        if command == "DefineContest":
            options = body.pop("options", None) or []
            precincts = body.pop("style_precincts", None) or []
            cid = (body.get("id") or "").strip() or uuidv7()
            body["id"] = cid
            out.append((command, body))
            if not isinstance(options, list):
                raise GraphError("bad_item", f"items[{i}].body.options must be a list")
            for j, opt in enumerate(options):
                if not isinstance(opt, dict):
                    raise GraphError("bad_item", f"items[{i}].options[{j}] must be an object")
                ob = dict(opt)
                ob["contest_id"] = cid
                out.append(("DefineOption", ob))
            if not isinstance(precincts, list):
                raise GraphError(
                    "bad_item", f"items[{i}].body.style_precincts must be a list"
                )
            for precinct in precincts:
                pid = str(precinct).strip()
                if not pid:
                    raise GraphError("missing_field", "style precinct_id required")
                out.append(
                    (
                        "AssignStyleContest",
                        {"precinct_id": pid, "contest_id": cid},
                    )
                )
            continue
        if command != "AssignStyleContest":
            body["id"] = (body.get("id") or "").strip() or uuidv7()
        out.append((command, body))
    return out


def preflight(ledger: Any, items: list[tuple[str, dict]]) -> None:
    ensure_table(ledger)
    overlay_ids: set[str] = set()
    overlay_contests: set[str] = set()
    overlay_parties: set[str] = set()
    overlay_units: set[str] = set()
    for command, body in items:
        if command == "DefineParty":
            _leaf_party(body)
            abbr = (body.get("abbreviation") or body.get("Abbreviation") or "").strip()
            key = abbr.lower()
            if key in overlay_parties or _party_taken(ledger, abbr):
                raise GraphError(
                    "duplicate_party",
                    "abbreviation already in the catalog",
                    409,
                )
            overlay_parties.add(key)
            _take_id(ledger, overlay_ids, body.get("id"))
            continue
        if command == "DefineContest":
            _leaf_contest(body)
            cid = (body.get("id") or "").strip()
            _take_id(ledger, overlay_ids, cid)
            overlay_contests.add(cid)
            for pid in body.get("PrimaryPartyIds") or []:
                if not _party_known(ledger, overlay_parties, str(pid)):
                    raise GraphError(
                        "no_party",
                        "PrimaryPartyIds points at a party that does not exist",
                    )
            district = (body.get("ElectionDistrictId") or "").strip()
            if district and not _unit_known(ledger, overlay_units, district):
                raise GraphError(
                    "no_reporting_unit",
                    "ElectionDistrictId is not an accepted reporting unit",
                )
            continue
        if command == "DefineOption":
            _leaf_option(body)
            cid = body["contest_id"]
            if cid not in overlay_contests and not _contest_live(ledger, cid):
                raise GraphError("no_contest", "contest_id is not an accepted contest")
            party = (body.get("party_id") or "").strip()
            if party and not _party_known(ledger, overlay_parties, party):
                raise GraphError(
                    "no_party",
                    "party_id is not an accepted party abbreviation",
                )
            _take_id(ledger, overlay_ids, body.get("id"))
            continue
        if command == "AssignStyleContest":
            if not (body.get("precinct_id") or "").strip():
                raise GraphError("missing_field", "body.precinct_id required")
            cid = (body.get("contest_id") or "").strip()
            if not cid:
                raise GraphError("missing_field", "body.contest_id required")
            if cid not in overlay_contests and not _contest_live(ledger, cid):
                raise GraphError("no_contest", "contest_id is not an accepted contest")
            continue
        if command in GOV_CATALOG_COMMANDS:
            msg = validate_nist(command, body)
            if msg:
                code = (
                    "bad_kind"
                    if "Type must" in msg
                    else ("missing_field" if "required" in msg else "bad_request")
                )
                raise GraphError(code, msg)
            oid = (body.get("id") or "").strip()
            _take_id(ledger, overlay_ids, oid)
            if command == "DefineReportingUnit" and oid:
                overlay_units.add(oid)
            continue
        raise GraphError("unknown_graph_command", f"{command} is not a definition leaf")


def apply_graph(ledger: Any, items: list[tuple[str, dict]], apply_one: ApplyFn) -> tuple[str, list[dict]]:
    ledger.begin_tx()
    extras: list[dict] = []
    try:
        for command, body in items:
            tx, extra = apply_one(command, body)
            extras.append({"command": command, "ledger_tx_id": tx, **extra})
        env = ledger.append_fact(
            "ZTE.SubmitElectionDefinition",
            {
                "@type": "ZTE.SubmitElectionDefinition",
                "item_count": len(items),
                "items": extras,
            },
        )
        ledger.commit_tx()
        return env, extras
    except Exception:
        ledger.rollback_tx()
        raise


def _leaf_party(body: dict) -> None:
    if not (body.get("name") or "").strip():
        raise GraphError("missing_field", "body.name required")
    abbr = (body.get("abbreviation") or body.get("Abbreviation") or "").strip()
    if not abbr:
        raise GraphError("missing_field", "body.abbreviation required")


def _leaf_contest(body: dict) -> None:
    if body.get("kind") not in CONTEST_KINDS:
        raise GraphError("bad_kind", "kind must be a NIST contest class ZTE serves")
    if body.get("kind") not in MEASURE_KINDS and not (body.get("name") or "").strip():
        raise GraphError("missing_field", "body.name required")


def _leaf_option(body: dict) -> None:
    if not body.get("contest_id"):
        raise GraphError("missing_field", "body.contest_id required")
    seq = body.get("sequence")
    if body.get("write_in"):
        if seq not in (None, []):
            if not isinstance(seq, list):
                raise GraphError("bad_sequence", "write-in sequence must be empty")
    elif seq in (None, []):
        pass
    elif not isinstance(seq, list) or len(seq) < 2:
        raise GraphError(
            "bad_sequence", "body.sequence needs party and candidate slots when present"
        )


def _take_id(ledger: Any, overlay_ids: set[str], oid: str | None) -> None:
    if not oid:
        return
    if oid in overlay_ids or _id_on_ledger(ledger, oid):
        raise GraphError("duplicate_id", "id already exists", 409)
    overlay_ids.add(oid)


def _id_on_ledger(ledger: Any, oid: str) -> bool:
    for sql in (
        "SELECT 1 FROM contests WHERE id = ?",
        "SELECT 1 FROM contest_options WHERE id = ?",
        "SELECT 1 FROM parties WHERE id = ?",
        "SELECT 1 FROM nist_objects WHERE id = ?",
        "SELECT 1 FROM facts WHERE id = ?",
    ):
        try:
            row = ledger.con.execute(sql, [oid]).fetchone()
        except Exception:
            continue
        if row:
            return True
    return False


def _contest_live(ledger: Any, cid: str) -> bool:
    row = ledger.con.execute(
        "SELECT 1 FROM contests WHERE id = ? AND valid = TRUE", [cid]
    ).fetchone()
    return bool(row)


def _party_taken(ledger: Any, abbr: str) -> bool:
    row = ledger.con.execute(
        """
        SELECT 1 FROM parties
        WHERE valid = TRUE AND lower(abbreviation) = lower(?)
        """,
        [abbr],
    ).fetchone()
    return bool(row)


def _party_known(ledger: Any, overlay: set[str], abbr: str) -> bool:
    if abbr.lower() in overlay:
        return True
    return _party_taken(ledger, abbr)


def _unit_known(ledger: Any, overlay: set[str], oid: str) -> bool:
    if oid in overlay:
        return True
    try:
        row = ledger.con.execute(
            """
            SELECT 1 FROM nist_objects
            WHERE id = ? AND valid = TRUE AND kind = 'reporting_unit'
            """,
            [oid],
        ).fetchone()
    except Exception:
        return False
    return bool(row)
