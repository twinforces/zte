"""Rebuild DuckDB from a Fabric JSON export.

Why: DuckDB's JSON import is the fast path. ListFacts is already a JSON array;
wrap each fact as {id, fact_type, body_json} and `read_json`. Project with
SQL, not a Python row loop. This module never appends back to Fabric.
"""

from __future__ import annotations

import json
import os
import tempfile
from typing import Any

from ledger import utc_now


def export_facts(facts: list[dict]) -> str:
    """Uniform JSON array DuckDB can ingest in one `read_json`."""
    rows = []
    for fact in facts:
        fid = fact.get("id")
        if not fid:
            continue
        ftype = str(fact.get("fact_type") or fact.get("@type") or "")
        rows.append(
            {
                "id": fid,
                "fact_type": ftype,
                "body_json": json.dumps(fact, separators=(",", ":")),
            }
        )
    return json.dumps(rows, separators=(",", ":"))


def rebuild_from_facts(ledger: Any, facts: list[dict]) -> int:
    if not facts:
        return 0
    payload = export_facts(facts)
    if payload == "[]":
        return 0
    fd, path = tempfile.mkstemp(prefix="zte-fabric-", suffix=".json")
    try:
        os.write(fd, payload.encode())
        os.close(fd)
        fd = -1
        return _project(ledger, path)
    finally:
        if fd >= 0:
            os.close(fd)
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass


def _project(ledger: Any, path: str) -> int:
    ts = utc_now()
    con = ledger.con
    con.execute("DROP TABLE IF EXISTS fabric_export")
    con.execute(
        """
        CREATE TEMP TABLE fabric_export AS
        SELECT * FROM read_json(?, format := 'array', auto_detect := true)
        """,
        [path],
    )
    before = con.execute("SELECT COUNT(*)::INTEGER FROM facts").fetchone()[0]
    con.execute(
        """
        INSERT INTO facts (id, fact_type, body_json, ts)
        SELECT e.id, e.fact_type, e.body_json, coalesce(
          json_extract_string(e.body_json, '$.at'),
          ?
        )
        FROM fabric_export e
        WHERE NOT EXISTS (SELECT 1 FROM facts f WHERE f.id = e.id)
        """,
        [ts],
    )
    applied = con.execute("SELECT COUNT(*)::INTEGER FROM facts").fetchone()[0] - before

    con.execute(
        """
        INSERT INTO voters (id, given_name, family_name, precinct_id, valid, created_at, vri_json)
        SELECT
          json_extract_string(e.body_json, '$.voter_id'),
          coalesce(json_extract_string(e.body_json, '$.given_name'), ''),
          coalesce(json_extract_string(e.body_json, '$.family_name'), ''),
          coalesce(json_extract_string(e.body_json, '$.precinct_id'), ''),
          TRUE,
          ?,
          e.body_json
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.RegisterVoter'
          AND json_extract_string(e.body_json, '$.voter_id') IS NOT NULL
          AND NOT EXISTS (
            SELECT 1 FROM voters v
            WHERE v.id = json_extract_string(e.body_json, '$.voter_id')
          )
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO contests (
          id, name, kind, vote_for, write_in, break_before, keep_together,
          column_break, group_label, divider_after, valid, created_at, err_json
        )
        SELECT
          json_extract_string(e.body_json, '$.contest_id'),
          coalesce(json_extract_string(e.body_json, '$.name'), ''),
          coalesce(json_extract_string(e.body_json, '$.kind'), 'candidate_office'),
          coalesce(json_extract(e.body_json, '$.vote_for')::INTEGER, 1),
          coalesce(json_extract(e.body_json, '$.write_in')::BOOLEAN, FALSE),
          coalesce(json_extract(e.body_json, '$.break_before')::BOOLEAN, FALSE),
          coalesce(json_extract(e.body_json, '$.keep_together')::BOOLEAN, TRUE),
          coalesce(json_extract(e.body_json, '$.column_break')::BOOLEAN, FALSE),
          json_extract_string(e.body_json, '$.group'),
          coalesce(json_extract(e.body_json, '$.divider_after')::BOOLEAN, FALSE),
          TRUE,
          ?,
          e.body_json
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.DefineContest'
          AND json_extract_string(e.body_json, '$.contest_id') IS NOT NULL
          AND NOT EXISTS (
            SELECT 1 FROM contests c
            WHERE c.id = json_extract_string(e.body_json, '$.contest_id')
          )
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO contest_options
          (id, contest_id, name, party_id, sequence_json, valid, created_at, party)
        SELECT
          json_extract_string(e.body_json, '$.option_id'),
          json_extract_string(e.body_json, '$.contest_id'),
          coalesce(json_extract_string(e.body_json, '$.name'), ''),
          json_extract_string(e.body_json, '$.party_id'),
          coalesce(to_json(json_extract(e.body_json, '$.sequence')), '[]'),
          TRUE,
          ?,
          json_extract_string(e.body_json, '$.party')
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.DefineOption'
          AND json_extract_string(e.body_json, '$.option_id') IS NOT NULL
          AND NOT EXISTS (
            SELECT 1 FROM contest_options o
            WHERE o.id = json_extract_string(e.body_json, '$.option_id')
          )
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO parties (id, abbreviation, name, valid, created_at, nist_json)
        SELECT
          json_extract_string(e.body_json, '$.party_id'),
          coalesce(json_extract_string(e.body_json, '$.abbreviation'), ''),
          coalesce(json_extract_string(e.body_json, '$.name'), ''),
          TRUE,
          ?,
          e.body_json
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.DefineParty'
          AND json_extract_string(e.body_json, '$.party_id') IS NOT NULL
          AND NOT EXISTS (
            SELECT 1 FROM parties p
            WHERE p.id = json_extract_string(e.body_json, '$.party_id')
          )
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO nist_objects (id, kind, valid, created_at, body_json)
        SELECT
          e.id,
          CASE e.fact_type
            WHEN 'ZTE.DefineReportingUnit' THEN 'reporting_unit'
            WHEN 'ZTE.DefineOffice' THEN 'office'
            WHEN 'ZTE.DefineElectionAdministration' THEN 'election_administration'
            WHEN 'ZTE.DefinePollingLocation' THEN 'polling_location'
            WHEN 'ZTE.DefineHeader' THEN 'header'
            WHEN 'ZTE.DefineCoalition' THEN 'coalition'
            WHEN 'ZTE.RecordPartyRegistration' THEN 'party_registration'
            WHEN 'ZTE.RecordElectionEvent' THEN 'election_event'
            WHEN 'ZTE.RecordVoterParticipation' THEN 'voter_participation'
            WHEN 'ZTE.RecordBallotRequestResponse' THEN 'request_response'
          END,
          TRUE,
          ?,
          e.body_json
        FROM fabric_export e
        WHERE e.fact_type IN (
          'ZTE.DefineReportingUnit',
          'ZTE.DefineOffice',
          'ZTE.DefineElectionAdministration',
          'ZTE.DefinePollingLocation',
          'ZTE.DefineHeader',
          'ZTE.DefineCoalition',
          'ZTE.RecordPartyRegistration',
          'ZTE.RecordElectionEvent',
          'ZTE.RecordVoterParticipation',
          'ZTE.RecordBallotRequestResponse'
        )
          AND NOT EXISTS (SELECT 1 FROM nist_objects n WHERE n.id = e.id)
        """,
        [ts],
    )
    con.execute(
        """
        UPDATE nist_objects SET valid = FALSE
        WHERE id IN (
          SELECT json_extract_string(e.body_json, '$.record_id')
          FROM fabric_export e
          WHERE e.fact_type = 'ZTE.SoftDeleteAttribution'
            AND json_extract_string(e.body_json, '$.kind') = 'nist_object'
        )
        """
    )
    con.execute(
        """
        INSERT INTO style_contests (
          id, precinct_id, contest_id, break_before, keep_together,
          column_break, group_label, divider_after, rotation_index,
          split_of, valid, created_at
        )
        SELECT
          json_extract_string(e.body_json, '$.assignment_id'),
          coalesce(json_extract_string(e.body_json, '$.precinct_id'), ''),
          coalesce(json_extract_string(e.body_json, '$.contest_id'), ''),
          json_extract(e.body_json, '$.break_before')::BOOLEAN,
          json_extract(e.body_json, '$.keep_together')::BOOLEAN,
          json_extract(e.body_json, '$.column_break')::BOOLEAN,
          json_extract_string(e.body_json, '$.group'),
          json_extract(e.body_json, '$.divider_after')::BOOLEAN,
          json_extract(e.body_json, '$.rotation_index')::INTEGER,
          json_extract_string(e.body_json, '$.split_of'),
          TRUE,
          ?
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.AssignStyleContest'
          AND json_extract_string(e.body_json, '$.assignment_id') IS NOT NULL
          AND NOT EXISTS (
            SELECT 1 FROM style_contests s
            WHERE s.id = json_extract_string(e.body_json, '$.assignment_id')
          )
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO published_ballot_defs (
          id, precinct_id, ballot_style_id, book_json, yaml_text,
          yaml_sha256, page_count, published_at
        )
        SELECT
          e.id,
          coalesce(json_extract_string(e.body_json, '$.precinct_id'), ''),
          coalesce(json_extract_string(e.body_json, '$.ballot_style_id'), ''),
          coalesce(to_json(json_extract(e.body_json, '$.book')), '{}'),
          coalesce(json_extract_string(e.body_json, '$.yaml_text'), ''),
          coalesce(json_extract_string(e.body_json, '$.yaml_sha256'), ''),
          coalesce(json_extract(e.body_json, '$.page_count')::INTEGER, 0),
          ?
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.PublishedBallotDefinition'
          AND NOT EXISTS (SELECT 1 FROM published_ballot_defs p WHERE p.id = e.id)
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO issued_sheets (
          id, precinct_id, printed_code, ballot_style_id, payloads_json,
          page_count, issued_at
        )
        SELECT
          e.id,
          coalesce(json_extract_string(e.body_json, '$.precinct_id'), ''),
          coalesce(json_extract_string(e.body_json, '$.printed_code'), ''),
          coalesce(json_extract_string(e.body_json, '$.ballot_style_id'), ''),
          coalesce(to_json(json_extract(e.body_json, '$.payloads')), '[]'),
          coalesce(json_extract(e.body_json, '$.page_count')::INTEGER, 0),
          ?
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.IssuedSheet'
          AND NOT EXISTS (SELECT 1 FROM issued_sheets i WHERE i.id = e.id)
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO passkey_placeholder (credential_id, key_id, created_at)
        SELECT
          json_extract_string(e.body_json, '$.credential_id'),
          json_extract_string(e.body_json, '$.key_id'),
          ?
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.PasskeyPlaceholderBound'
          AND json_extract_string(e.body_json, '$.credential_id') IS NOT NULL
          AND NOT EXISTS (
            SELECT 1 FROM passkey_placeholder p
            WHERE p.credential_id = json_extract_string(e.body_json, '$.credential_id')
          )
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO proposals (id, command_name, body_json, status, created_at)
        SELECT DISTINCT
          json_extract_string(e.body_json, '$.proposal_id'),
          '',
          '{}',
          'pending',
          ?
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.ProposalEndorsement'
          AND json_extract_string(e.body_json, '$.proposal_id') IS NOT NULL
          AND NOT EXISTS (
            SELECT 1 FROM proposals p
            WHERE p.id = json_extract_string(e.body_json, '$.proposal_id')
          )
        """,
        [ts],
    )
    con.execute(
        """
        INSERT INTO proposals (id, command_name, body_json, status, created_at)
        SELECT
          e.id,
          coalesce(json_extract_string(e.body_json, '$.command_name'), ''),
          coalesce(to_json(json_extract(e.body_json, '$.body')), '{}'),
          coalesce(json_extract_string(e.body_json, '$.status'), 'pending'),
          ?
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.PendingProposal'
          AND NOT EXISTS (SELECT 1 FROM proposals p WHERE p.id = e.id)
        """,
        [ts],
    )
    con.execute(
        """
        UPDATE proposals SET
          command_name = coalesce(json_extract_string(e.body_json, '$.command_name'), proposals.command_name),
          body_json = coalesce(to_json(json_extract(e.body_json, '$.body')), proposals.body_json),
          status = coalesce(json_extract_string(e.body_json, '$.status'), proposals.status)
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.PendingProposal' AND proposals.id = e.id
        """
    )
    con.execute(
        """
        INSERT INTO proposal_sigs (proposal_id, seat_id, key_id)
        SELECT
          json_extract_string(e.body_json, '$.proposal_id'),
          json_extract_string(e.body_json, '$.seat_id'),
          coalesce(
            json_extract_string(e.body_json, '$.key_id'),
            json_extract_string(e.body_json, '$.seat_id')
          )
        FROM fabric_export e
        WHERE e.fact_type = 'ZTE.ProposalEndorsement'
          AND json_extract_string(e.body_json, '$.proposal_id') IS NOT NULL
          AND json_extract_string(e.body_json, '$.seat_id') IS NOT NULL
          AND NOT EXISTS (
            SELECT 1 FROM proposal_sigs s
            WHERE s.proposal_id = json_extract_string(e.body_json, '$.proposal_id')
              AND s.seat_id = json_extract_string(e.body_json, '$.seat_id')
          )
        """
    )
    con.execute(
        """
        UPDATE proposals SET status = 'accepted'
        WHERE id IN (
          SELECT proposal_id FROM proposal_sigs
          GROUP BY proposal_id HAVING COUNT(*) >= 3
        )
        """
    )
    con.execute(
        """
        UPDATE voters SET valid = FALSE
        WHERE id IN (
          SELECT json_extract_string(body_json, '$.record_id')
          FROM fabric_export
          WHERE fact_type = 'ZTE.SoftDeleteAttribution'
            AND coalesce(json_extract_string(body_json, '$.kind'), 'voter') = 'voter'
        )
        """
    )
    con.execute(
        """
        UPDATE contests SET valid = FALSE
        WHERE id IN (
          SELECT json_extract_string(body_json, '$.record_id')
          FROM fabric_export
          WHERE fact_type = 'ZTE.SoftDeleteAttribution'
            AND json_extract_string(body_json, '$.kind') = 'contest'
        )
        """
    )
    con.execute(
        """
        UPDATE contest_options SET valid = FALSE
        WHERE id IN (
          SELECT json_extract_string(body_json, '$.record_id')
          FROM fabric_export
          WHERE fact_type = 'ZTE.SoftDeleteAttribution'
            AND json_extract_string(body_json, '$.kind') = 'option'
        )
        """
    )
    con.execute(
        """
        UPDATE style_contests SET valid = FALSE
        WHERE id IN (
          SELECT json_extract_string(body_json, '$.record_id')
          FROM fabric_export
          WHERE fact_type = 'ZTE.SoftDeleteAttribution'
            AND json_extract_string(body_json, '$.kind') = 'style_contest'
        )
        """
    )
    cut = con.execute(
        """
        SELECT id, json_extract_string(body_json, '$.cutoff_at')
        FROM fabric_export
        WHERE fact_type = 'ZTE.RollCutoff'
        ORDER BY id DESC
        LIMIT 1
        """
    ).fetchone()
    if cut and cut[1]:
        cutoff_id, cutoff_at = cut
        con.execute("DELETE FROM cutoff WHERE id = 1")
        con.execute(
            "INSERT INTO cutoff (id, cutoff_at) VALUES (1, ?)", [cutoff_at]
        )
        con.execute("DELETE FROM mirror_frozen")
        con.execute(
            """
            INSERT INTO mirror_frozen
            SELECT
              json_extract_string(r.body_json, '$.voter_id'),
              coalesce(json_extract_string(r.body_json, '$.given_name'), ''),
              coalesce(json_extract_string(r.body_json, '$.family_name'), ''),
              coalesce(json_extract_string(r.body_json, '$.precinct_id'), ''),
              NOT EXISTS (
                SELECT 1 FROM fabric_export d
                WHERE d.fact_type = 'ZTE.SoftDeleteAttribution'
                  AND coalesce(json_extract_string(d.body_json, '$.kind'), 'voter') = 'voter'
                  AND json_extract_string(d.body_json, '$.record_id')
                    = json_extract_string(r.body_json, '$.voter_id')
                  AND d.id < ?
              ),
              ?
            FROM fabric_export r
            WHERE r.fact_type = 'ZTE.RegisterVoter'
              AND r.id < ?
              AND json_extract_string(r.body_json, '$.voter_id') IS NOT NULL
            """,
            [cutoff_id, ts, cutoff_id],
        )
    con.execute("DROP TABLE IF EXISTS fabric_export")
    return applied
