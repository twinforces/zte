"""NIST catalog objects that election definition and the roll actually need.

One DuckDB table, many NIST @types. Soft-delete only. Government clerk for
Define*. Door-shaped records (participation, request response, events) are
enrolled officials, immediately live.
"""

from __future__ import annotations

import json
from typing import Any

from uuidv7 import uuidv7
from ledger import Ledger, utc_now

REPORTING_UNIT_TYPES = frozenset(
    {
        "ballot-batch",
        "ballot-style-area",
        "borough",
        "city",
        "city-council",
        "combined-precinct",
        "congressional",
        "country",
        "county",
        "county-council",
        "drop-box",
        "judicial",
        "municipality",
        "other",
        "polling-place",
        "precinct",
        "school",
        "special",
        "split-precinct",
        "state",
        "state-house",
        "state-senate",
        "town",
        "township",
        "utility",
        "village",
        "vote-center",
        "ward",
        "water",
    }
)

CONTEST_KINDS = frozenset(
    {
        "candidate_office",
        "initiative",
        "proposition",
        "retention",
        "party",
        "straight_party",
        "party_preference",
        "activation",
    }
)
MEASURE_KINDS = frozenset(
    {"initiative", "proposition", "retention", "activation"}
)

GOV_CATALOG_COMMANDS = frozenset(
    {
        "DefineReportingUnit",
        "DefineOffice",
        "DefineElectionAdministration",
        "DefinePollingLocation",
        "DefineHeader",
        "DefineCoalition",
        "RecordPartyRegistration",
        "SoftDeleteNistObject",
    }
)
LIVE_CATALOG_COMMANDS = frozenset(
    {
        "RecordElectionEvent",
        "RecordVoterParticipation",
        "RecordBallotRequestResponse",
    }
)
CATALOG_COMMANDS = GOV_CATALOG_COMMANDS | LIVE_CATALOG_COMMANDS

KIND_FOR_COMMAND = {
    "DefineReportingUnit": "reporting_unit",
    "DefineOffice": "office",
    "DefineElectionAdministration": "election_administration",
    "DefinePollingLocation": "polling_location",
    "DefineHeader": "header",
    "DefineCoalition": "coalition",
    "RecordPartyRegistration": "party_registration",
    "RecordElectionEvent": "election_event",
    "RecordVoterParticipation": "voter_participation",
    "RecordBallotRequestResponse": "request_response",
}

NIST_TYPE = {
    "reporting_unit": "ElectionResults.ReportingUnit",
    "office": "ElectionResults.Office",
    "election_administration": "ElectionResults.ElectionAdministration",
    "polling_location": "VRI.ReportingUnit",
    "header": "ElectionResults.Header",
    "coalition": "ElectionResults.Coalition",
    "party_registration": "ElectionResults.PartyRegistration",
    "election_event": "EventLogging.Event",
    "voter_participation": "VRI.VoterParticipation",
    "request_response": "VRI.RequestSuccess",
}

LIST_QUERY = {
    "ListReportingUnits": "reporting_unit",
    "ListOffices": "office",
    "ListElectionAdministrations": "election_administration",
    "ListPollingLocations": "polling_location",
    "ListHeaders": "header",
    "ListCoalitions": "coalition",
    "ListPartyRegistrations": "party_registration",
    "ElectionEventLog": "election_event",
}

QUERY_NAMES = frozenset(LIST_QUERY) | {
    "VoterParticipation",
    "VoterRecordResults",
}


def intl(name: str) -> dict:
    return {
        "@type": "ElectionResults.InternationalizedText",
        "Text": [
            {
                "@type": "ElectionResults.LanguageString",
                "Language": "en",
                "Value": name,
            }
        ],
    }


def ensure_table(ledger: Ledger) -> None:
    ledger.con.execute(
        """
        CREATE TABLE IF NOT EXISTS nist_objects (
          id VARCHAR PRIMARY KEY,
          kind VARCHAR NOT NULL,
          valid BOOLEAN NOT NULL,
          created_at VARCHAR NOT NULL,
          body_json VARCHAR NOT NULL
        )
        """
    )


def validate(command_name: str, body: dict) -> str | None:
    if command_name == "DefineReportingUnit":
        unit_type = body.get("Type") or body.get("type")
        if unit_type not in REPORTING_UNIT_TYPES:
            return "Type must be an ElectionResults.ReportingUnitType"
        if not (body.get("name") or body.get("Name") or body.get("Number")):
            return "body.name or Number required"
    if command_name == "DefineOffice" and not (body.get("name") or body.get("Name")):
        return "body.name required"
    if command_name == "DefinePollingLocation" and not (
        body.get("name") or body.get("Name")
    ):
        return "body.name required"
    if command_name == "DefineHeader" and not (body.get("name") or body.get("Name")):
        return "body.name required"
    if command_name == "DefineCoalition" and not (body.get("name") or body.get("Name")):
        return "body.name required"
    if command_name == "RecordPartyRegistration":
        if body.get("Count") is None and body.get("count") is None:
            return "body.Count required"
        if not (body.get("PartyId") or body.get("party_id")):
            return "body.PartyId required"
    if command_name == "RecordElectionEvent" and not (
        body.get("Type") or body.get("type")
    ):
        return "body.Type required"
    if command_name == "RecordVoterParticipation":
        if not body.get("voter_id"):
            return "body.voter_id required"
        if not (body.get("election_name") or body.get("Election")):
            return "body.election_name or Election required"
    if command_name == "RecordBallotRequestResponse":
        if not body.get("voter_id"):
            return "body.voter_id required"
        outcome = (body.get("outcome") or "success").strip()
        if outcome not in ("success", "rejection", "error"):
            return "body.outcome must be success, rejection, or error"
    if command_name == "SoftDeleteNistObject" and not body.get("record_id"):
        return "body.record_id required"
    return None


def _shape(kind: str, oid: str, body: dict) -> dict:
    nist_type = NIST_TYPE[kind]
    name = (body.get("name") or "") if isinstance(body.get("name"), str) else ""
    if not name and isinstance(body.get("Name"), str):
        name = body["Name"]
    doc: dict[str, Any] = {"@id": oid, "@type": nist_type}
    if kind == "reporting_unit":
        doc["Type"] = body.get("Type") or body.get("type")
        if name:
            doc["Name"] = intl(name)
        if body.get("Number"):
            doc["Number"] = str(body["Number"])
        if body.get("IsMailOnly") is not None:
            doc["IsMailOnly"] = bool(body["IsMailOnly"])
        if body.get("LatLng"):
            doc["SpatialDimension"] = {
                "@type": "ElectionResults.SpatialDimension",
                "MapUri": body.get("MapUri"),
            }
            doc["LatLng"] = body["LatLng"]
        elif body.get("latitude") is not None:
            doc["LatLng"] = {
                "@type": "ElectionResults.LatLng",
                "Latitude": float(body["latitude"]),
                "Longitude": float(body["longitude"]),
                "Source": body.get("geocode_source") or "clerk",
            }
    elif kind == "office":
        doc["Name"] = intl(name)
        if body.get("ElectionDistrictId"):
            doc["ElectionDistrictId"] = body["ElectionDistrictId"]
        if body.get("IsPartisan") is not None:
            doc["IsPartisan"] = bool(body["IsPartisan"])
        if body.get("FilingDeadline"):
            doc["FilingDeadline"] = body["FilingDeadline"]
    elif kind == "election_administration":
        if name:
            doc["Name"] = name
        if body.get("email") or body.get("phone"):
            contact = {"@type": "ElectionResults.ContactInformation"}
            if name:
                contact["Name"] = name
            uri = []
            if body.get("email"):
                uri.append(f"mailto:{body['email']}")
            if uri:
                contact["Uri"] = uri
            if body.get("phone"):
                contact["Phone"] = [str(body["phone"])]
            doc["ContactInformation"] = contact
    elif kind == "polling_location":
        doc["Type"] = body.get("Type") or "polling-place"
        doc["Name"] = name
    elif kind == "header":
        doc["Name"] = intl(name)
    elif kind == "coalition":
        doc["Name"] = intl(name)
        if body.get("ContestIds"):
            doc["ContestIds"] = list(body["ContestIds"])
        if body.get("PartyIds"):
            doc["PartyIds"] = list(body["PartyIds"])
    elif kind == "party_registration":
        doc.pop("@id", None)
        doc["Count"] = int(body.get("Count") if body.get("Count") is not None else body["count"])
        doc["PartyId"] = body.get("PartyId") or body.get("party_id")
        if body.get("GpUnitId"):
            doc["GpUnitId"] = body["GpUnitId"]
    elif kind == "election_event":
        doc.pop("@id", None)
        doc["Id"] = oid
        doc["Type"] = body.get("Type") or body.get("type")
        doc["Disposition"] = body.get("Disposition") or "success"
        doc["TimeStamp"] = body.get("TimeStamp") or utc_now()
        doc["Sequence"] = str(body.get("Sequence") or oid)
        if body.get("Description"):
            doc["Description"] = body["Description"]
        if body.get("Details"):
            doc["Details"] = body["Details"]
        if body.get("UserId") or body.get("actor_key_id"):
            doc["UserId"] = body.get("UserId") or body.get("actor_key_id")
        if body.get("Severity"):
            doc["Severity"] = body["Severity"]
    elif kind == "voter_participation":
        doc.pop("@id", None)
        election = body.get("Election")
        if not isinstance(election, dict):
            election = {
                "@type": "VRI.Election",
                "Name": body.get("election_name") or "general",
                "StartDate": body.get("election_start") or "2026-11-03",
            }
        doc["Election"] = election
        doc["voter_id"] = body["voter_id"]
        if body.get("PollingLocation") or body.get("polling_location"):
            loc = body.get("PollingLocation")
            if not isinstance(loc, dict):
                loc = {
                    "@type": "VRI.ReportingUnit",
                    "Type": "polling-place",
                    "Name": body.get("polling_location"),
                }
            doc["PollingLocation"] = loc
        if body.get("channel"):
            doc["channel"] = body["channel"]
        if body.get("status"):
            doc["status"] = body["status"]
    elif kind == "request_response":
        outcome = (body.get("outcome") or "success").strip()
        if outcome == "rejection":
            doc["@type"] = "VRI.RequestRejection"
        elif outcome == "error":
            doc["@type"] = "VRI.RequestError"
        else:
            doc["@type"] = "VRI.RequestSuccess"
        doc["voter_id"] = body["voter_id"]
        if body.get("EffectiveDate"):
            doc["EffectiveDate"] = body["EffectiveDate"]
        if body.get("Action"):
            doc["Action"] = body["Action"]
        if body.get("message"):
            doc["message"] = body["message"]
    extra = {
        k: v
        for k, v in body.items()
        if k
        not in {
            "name",
            "Name",
            "Type",
            "type",
            "Number",
            "IsMailOnly",
            "LatLng",
            "latitude",
            "longitude",
            "geocode_source",
            "MapUri",
            "ElectionDistrictId",
            "IsPartisan",
            "FilingDeadline",
            "email",
            "phone",
            "ContestIds",
            "PartyIds",
            "Count",
            "count",
            "PartyId",
            "party_id",
            "GpUnitId",
            "Disposition",
            "TimeStamp",
            "Sequence",
            "Description",
            "Details",
            "UserId",
            "actor_key_id",
            "Severity",
            "Election",
            "election_name",
            "election_start",
            "voter_id",
            "PollingLocation",
            "polling_location",
            "channel",
            "status",
            "outcome",
            "EffectiveDate",
            "Action",
            "message",
            "record_id",
        }
        and v is not None
    }
    for key, val in extra.items():
        doc.setdefault(key, val)
    return doc


def apply(ledger: Ledger, command_name: str, body: dict, actor: str) -> tuple[str, dict]:
    ensure_table(ledger)
    if command_name == "SoftDeleteNistObject":
        rid = body["record_id"]
        ledger.con.execute(
            "UPDATE nist_objects SET valid = FALSE WHERE id = ?", [rid]
        )
        attr = {
            "@type": "ZTE.SoftDeleteAttribution",
            "record_id": rid,
            "kind": "nist_object",
            "valid": False,
            "at": utc_now(),
        }
        if body.get("reason"):
            attr["reason"] = body["reason"]
        tx = ledger.append_fact(
            "ZTE.SoftDeleteAttribution",
            attr,
        )
        return tx, {"record_id": rid}
    kind = KIND_FOR_COMMAND[command_name]
    oid = (body.get("id") or "").strip() or uuidv7()
    now = utc_now()
    payload = dict(body)
    payload["actor_key_id"] = actor
    doc = _shape(kind, oid, payload)
    ledger.con.execute(
        """
        INSERT INTO nist_objects (id, kind, valid, created_at, body_json)
        VALUES (?, ?, TRUE, ?, ?)
        """,
        [oid, kind, now, json.dumps(doc)],
    )
    tx = ledger.append_fact(
        f"ZTE.{command_name}",
        {"@type": f"ZTE.{command_name}", "id": oid, **doc},
    )
    extra = {"id": oid, "kind": kind, "@type": doc.get("@type")}
    if kind == "election_event":
        extra["event_id"] = oid
    if kind == "voter_participation":
        extra["voter_id"] = body.get("voter_id")
    return tx, extra


def list_kind(ledger: Ledger, kind: str) -> list[dict]:
    ensure_table(ledger)
    rows = ledger.con.execute(
        """
        SELECT id, kind, valid, created_at, body_json
        FROM nist_objects WHERE kind = ? ORDER BY created_at
        """,
        [kind],
    ).fetchall()
    out = []
    for r in rows:
        doc = json.loads(r[4] or "{}")
        doc["id"] = r[0]
        doc["valid"] = bool(r[2])
        doc["created_at"] = r[3]
        out.append(doc)
    return out


def participation_for(ledger: Ledger, voter_id: str) -> list[dict]:
    ensure_table(ledger)
    return [
        row
        for row in list_kind(ledger, "voter_participation")
        if row.get("voter_id") == voter_id and row.get("valid")
    ]


def voter_record_results(ledger: Ledger) -> dict:
    rows = ledger.con.execute(
        """
        SELECT id, given_name, family_name, precinct_id, valid, created_at, vri_json
        FROM voters ORDER BY created_at
        """
    ).fetchall()
    records = []
    for r in rows:
        extra = json.loads(r[6] or "{}")
        rec = {
            "@type": "VRI.VoterRecord",
            "id": r[0],
            "valid": bool(r[4]),
            "Voter": extra.get("Voter")
            or {
                "@type": "VRI.Voter",
                "Name": {
                    "@type": "VRI.Name",
                    "FirstName": r[1],
                    "LastName": r[2],
                },
            },
            "precinct_id": r[3],
        }
        for key in ("VoterStatus", "HavaIdRequired", "RequestMethod", "Form", "Type"):
            if key in extra:
                rec[key] = extra[key]
        records.append(rec)
    return {
        "@type": "VRI.VoterRecordResults",
        "VoterRecord": records,
    }
