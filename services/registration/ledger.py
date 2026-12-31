"""DuckDB working set plus optional Fabric ink.

Why a fake: tests must run without a peer. Why DuckDB: local non-ledger
store is already DuckDB; the *port* is append-only JSON facts. When a
FabricLedgerDriver is attached, append_fact writes the peer first — DuckDB
is the cache. There is no hard_delete on purpose — that method would be a bug.
"""

from __future__ import annotations

import ipaddress
import json
import re
from contextvars import ContextVar
from datetime import datetime, timezone

import duckdb

from revoked_cache import RevokedCache, ttl_seconds
from uuidv7 import uuidv7

UTC = timezone.utc
_ACTOR: ContextVar[str | None] = ContextVar("zte_ledger_actor", default=None)
_WHY: ContextVar[str | None] = ContextVar("zte_ledger_why", default=None)
_CLIENT_IP: ContextVar[str | None] = ContextVar("zte_ledger_client_ip", default=None)
_USER_AGENT: ContextVar[str | None] = ContextVar("zte_ledger_user_agent", default=None)

_UA_MAX = 256
_HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,251}$")


def sanitize_client_ip(raw: str | None) -> str | None:
    """ASGI peer host. Not X-Forwarded-For. Not a voter id."""
    text = (raw or "").strip()
    if not text or len(text) > 253:
        return None
    try:
        return str(ipaddress.ip_address(text.split("%", 1)[0]))
    except ValueError:
        pass
    if _HOST_RE.fullmatch(text):
        return text
    return None


def sanitize_user_agent(raw: str | None) -> str | None:
    """Browser string from the User-Agent header. ASCII, truncated."""
    if not raw:
        return None
    cleaned = "".join(ch if 32 <= ord(ch) < 127 else " " for ch in raw)
    cleaned = " ".join(cleaned.split())
    if not cleaned:
        return None
    return cleaned[:_UA_MAX]

# Slice-1 seats. Labels are jurisdiction data; tests need a stable five.
BOOTSTRAP_SEATS = (
    ("gov", "government"),
    ("party-a", "party_a"),
    ("party-b", "party_b"),
    ("civic", "civic_observer"),
    ("auditor", "auditor"),
)


def utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Ledger:
    def __init__(self, path: str = ":memory:") -> None:
        self.con = duckdb.connect(path)
        self.con.execute(
            """
            CREATE TABLE IF NOT EXISTS facts (
              id VARCHAR PRIMARY KEY,
              fact_type VARCHAR NOT NULL,
              body_json VARCHAR NOT NULL,
              ts VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS idempotency (
              idempotency_key VARCHAR PRIMARY KEY,
              ledger_tx_id VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS seats (
              seat_id VARCHAR PRIMARY KEY,
              label VARCHAR NOT NULL,
              key_id VARCHAR
            );
            CREATE TABLE IF NOT EXISTS hardware_keys (
              key_id VARCHAR PRIMARY KEY,
              seat_id VARCHAR NOT NULL,
              valid BOOLEAN NOT NULL,
              enrolled_at VARCHAR NOT NULL,
              revoked_at VARCHAR,
              revoked_by VARCHAR,
              reason VARCHAR,
              precinct_scope VARCHAR NOT NULL DEFAULT '*',
              email VARCHAR,
              role VARCHAR,
              vouched_by VARCHAR,
              may_enroll VARCHAR,
              may_commands VARCHAR
            );
            CREATE TABLE IF NOT EXISTS proposals (
              id VARCHAR PRIMARY KEY,
              command_name VARCHAR NOT NULL,
              body_json VARCHAR NOT NULL,
              status VARCHAR NOT NULL,
              created_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS proposal_sigs (
              proposal_id VARCHAR NOT NULL,
              seat_id VARCHAR NOT NULL,
              key_id VARCHAR NOT NULL,
              PRIMARY KEY (proposal_id, seat_id)
            );
            CREATE TABLE IF NOT EXISTS voters (
              id VARCHAR PRIMARY KEY,
              given_name VARCHAR NOT NULL,
              family_name VARCHAR NOT NULL,
              precinct_id VARCHAR NOT NULL,
              valid BOOLEAN NOT NULL,
              created_at VARCHAR NOT NULL,
              vri_json VARCHAR
            );
            CREATE TABLE IF NOT EXISTS cutoff (
              id INTEGER PRIMARY KEY,
              cutoff_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS mirror_frozen (
              id VARCHAR PRIMARY KEY,
              given_name VARCHAR NOT NULL,
              family_name VARCHAR NOT NULL,
              precinct_id VARCHAR NOT NULL,
              valid BOOLEAN NOT NULL,
              created_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS passkey_challenges (
              challenge VARCHAR PRIMARY KEY,
              created_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS passkey_placeholder (
              credential_id VARCHAR PRIMARY KEY,
              key_id VARCHAR NOT NULL,
              created_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS contests (
              id VARCHAR PRIMARY KEY,
              name VARCHAR NOT NULL,
              kind VARCHAR NOT NULL,
              vote_for INTEGER NOT NULL,
              write_in BOOLEAN NOT NULL DEFAULT FALSE,
              break_before BOOLEAN NOT NULL DEFAULT FALSE,
              keep_together BOOLEAN NOT NULL DEFAULT TRUE,
              column_break BOOLEAN NOT NULL DEFAULT FALSE,
              group_label VARCHAR,
              divider_after BOOLEAN NOT NULL DEFAULT FALSE,
              valid BOOLEAN NOT NULL,
              created_at VARCHAR NOT NULL,
              err_json VARCHAR
            );
            CREATE TABLE IF NOT EXISTS parties (
              id VARCHAR PRIMARY KEY,
              abbreviation VARCHAR NOT NULL,
              name VARCHAR NOT NULL,
              valid BOOLEAN NOT NULL,
              created_at VARCHAR NOT NULL,
              nist_json VARCHAR
            );
            CREATE TABLE IF NOT EXISTS nist_objects (
              id VARCHAR PRIMARY KEY,
              kind VARCHAR NOT NULL,
              valid BOOLEAN NOT NULL,
              created_at VARCHAR NOT NULL,
              body_json VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS contest_options (
              id VARCHAR PRIMARY KEY,
              contest_id VARCHAR NOT NULL,
              name VARCHAR NOT NULL,
              party_id VARCHAR,
              sequence_json VARCHAR NOT NULL,
              valid BOOLEAN NOT NULL,
              created_at VARCHAR NOT NULL,
              party VARCHAR
            );
            CREATE TABLE IF NOT EXISTS style_contests (
              id VARCHAR PRIMARY KEY,
              precinct_id VARCHAR NOT NULL,
              contest_id VARCHAR NOT NULL,
              break_before BOOLEAN,
              keep_together BOOLEAN,
              column_break BOOLEAN,
              group_label VARCHAR,
              divider_after BOOLEAN,
              valid BOOLEAN NOT NULL,
              created_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS published_ballot_defs (
              id VARCHAR PRIMARY KEY,
              precinct_id VARCHAR NOT NULL,
              ballot_style_id VARCHAR NOT NULL,
              book_json VARCHAR NOT NULL,
              yaml_text VARCHAR NOT NULL,
              yaml_sha256 VARCHAR NOT NULL,
              page_count INTEGER NOT NULL,
              published_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS test_decks (
              id VARCHAR PRIMARY KEY,
              precinct_id VARCHAR NOT NULL,
              pattern VARCHAR NOT NULL,
              sheets_json VARCHAR NOT NULL,
              created_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS issued_sheets (
              id VARCHAR PRIMARY KEY,
              precinct_id VARCHAR NOT NULL,
              printed_code VARCHAR NOT NULL,
              ballot_style_id VARCHAR NOT NULL,
              payloads_json VARCHAR NOT NULL,
              page_count INTEGER NOT NULL,
              issued_at VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS canary_envelopes (
              precinct_id VARCHAR NOT NULL,
              hour_window_start VARCHAR NOT NULL,
              stuffed INTEGER NOT NULL,
              remaining INTEGER NOT NULL,
              PRIMARY KEY (precinct_id, hour_window_start)
            );
            CREATE TABLE IF NOT EXISTS canary_slips (
              slip_id VARCHAR PRIMARY KEY,
              precinct_id VARCHAR NOT NULL,
              hour_window_start VARCHAR NOT NULL,
              used BOOLEAN NOT NULL
            );
            CREATE TABLE IF NOT EXISTS canary_claims (
              id VARCHAR PRIMARY KEY,
              precinct_id VARCHAR NOT NULL,
              hour_window_start VARCHAR NOT NULL,
              slip_id VARCHAR NOT NULL,
              bind_sha256 VARCHAR NOT NULL UNIQUE,
              coupon_sha256 VARCHAR NOT NULL UNIQUE,
              claimed_at VARCHAR NOT NULL,
              revealed_at VARCHAR,
              checksum_id VARCHAR
            );
            CREATE TABLE IF NOT EXISTS image_commitments (
              printed_code VARCHAR PRIMARY KEY,
              committed_at VARCHAR NOT NULL
            );
            """
        )
        self.ballot_issue_key = None
        self.fabric = None
        self._tx_fabric: list[dict] | None = None
        self._tx_depth = 0
        self.revoked = RevokedCache(ttl=ttl_seconds(), loader=self._revoked_ids)
        now = utc_now()
        for seat_id, label in BOOTSTRAP_SEATS:
            self.con.execute(
                """
                INSERT INTO seats (seat_id, label, key_id)
                SELECT ?, ?, ?
                WHERE NOT EXISTS (SELECT 1 FROM seats WHERE seat_id = ?)
                """,
                [seat_id, label, seat_id, seat_id],
            )
            self.con.execute(
                """
                INSERT INTO hardware_keys (key_id, seat_id, valid, enrolled_at, precinct_scope)
                SELECT ?, ?, TRUE, ?, '*'
                WHERE NOT EXISTS (SELECT 1 FROM hardware_keys WHERE key_id = ?)
                """,
                [seat_id, seat_id, now, seat_id],
            )
        self.con.execute(
            "ALTER TABLE hardware_keys ADD COLUMN IF NOT EXISTS precinct_scope VARCHAR"
        )
        self.con.execute(
            "UPDATE hardware_keys SET precinct_scope = '*' WHERE precinct_scope IS NULL"
        )
        self.con.execute(
            "ALTER TABLE hardware_keys ADD COLUMN IF NOT EXISTS email VARCHAR"
        )
        self.con.execute(
            "ALTER TABLE hardware_keys ADD COLUMN IF NOT EXISTS role VARCHAR"
        )
        self.con.execute(
            "UPDATE hardware_keys SET role = 'official' WHERE role IS NULL OR role = ''"
        )
        self.con.execute(
            "ALTER TABLE hardware_keys ADD COLUMN IF NOT EXISTS vouched_by VARCHAR"
        )
        self.con.execute(
            "ALTER TABLE hardware_keys ADD COLUMN IF NOT EXISTS may_enroll VARCHAR"
        )
        self.con.execute(
            "ALTER TABLE hardware_keys ADD COLUMN IF NOT EXISTS may_commands VARCHAR"
        )
        self.con.execute(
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
        self.con.execute(
            "ALTER TABLE contests ADD COLUMN IF NOT EXISTS column_break BOOLEAN DEFAULT FALSE"
        )
        self.con.execute(
            "ALTER TABLE style_contests ADD COLUMN IF NOT EXISTS column_break BOOLEAN"
        )
        self.con.execute(
            "ALTER TABLE style_contests ADD COLUMN IF NOT EXISTS rotation_index INTEGER"
        )
        self.con.execute(
            "ALTER TABLE style_contests ADD COLUMN IF NOT EXISTS split_of VARCHAR"
        )
        self.con.execute(
            "ALTER TABLE issued_sheets ADD COLUMN IF NOT EXISTS printed_from VARCHAR"
        )
        self.con.execute(
            "ALTER TABLE contest_options ADD COLUMN IF NOT EXISTS party VARCHAR"
        )

    def attach_fabric(self, driver: object) -> None:
        """Permissioned ink. DuckDB stays the query working set."""
        self.fabric = driver

    def rebuild_from_fabric(self) -> int:
        if self.fabric is None:
            return 0
        from materialize import rebuild_from_facts

        try:
            facts = self.fabric.list_facts()
        except Exception:
            return 0
        return rebuild_from_facts(self, facts)

    def stamp_actor(self, actor: str | None) -> None:
        """Request-scoped writer. Every fact gets who when the command has a card."""
        _ACTOR.set(actor)

    def stamp_why(self, why: str | None) -> None:
        """Request-scoped clerk why. Does not replace a command reason."""
        text = (why or "").strip() or None
        _WHY.set(text)

    def current_why(self) -> str:
        return _WHY.get() or ""

    def stamp_web(self, client_ip: str | None, user_agent: str | None) -> None:
        """HTTP-observed client. Command JSON cannot set these."""
        _CLIENT_IP.set(sanitize_client_ip(client_ip))
        _USER_AGENT.set(sanitize_user_agent(user_agent))

    def record_history(self, record_id: str) -> list[dict]:
        """Facts that are this id, or mention it. Fabric does not overwrite one key."""
        needle = f'"{record_id}"'
        rows = self.con.execute(
            """
            SELECT id, fact_type, body_json, ts
            FROM facts
            WHERE id = ? OR instr(body_json, ?) > 0
            ORDER BY ts, id
            """,
            [record_id, needle],
        ).fetchall()
        lines = []
        for fid, ftype, raw, ts in rows:
            body = json.loads(raw)
            why = body.get("reason") or body.get("Description") or body.get("why")
            lines.append(
                {
                    "@type": "ZTE.HistoryLine",
                    "fact_id": fid,
                    "who": body.get("actor_key_id") or body.get("key_id"),
                    "what": body.get("@type") or ftype,
                    "when": body.get("at") or ts,
                    "why": why,
                    "client_ip": body.get("client_ip"),
                    "user_agent": body.get("user_agent"),
                    "body": body,
                }
            )
        return lines

    def append_fact(self, fact_type: str, body: dict) -> str:
        fid = body.get("id") or uuidv7()
        body = {**body, "id": fid}
        if "@type" not in body:
            body["@type"] = fact_type
        if "at" not in body:
            body["at"] = utc_now()
        actor = body.get("actor_key_id") or _ACTOR.get()
        if actor and "actor_key_id" not in body:
            body["actor_key_id"] = actor
        why = body.get("why") or _WHY.get()
        if why and "why" not in body:
            body["why"] = why
        ip = _CLIENT_IP.get()
        ua = _USER_AGENT.get()
        if ip:
            body["client_ip"] = ip
        else:
            body.pop("client_ip", None)
        if ua:
            body["user_agent"] = ua
        else:
            body.pop("user_agent", None)
        ink = {**body, "fact_type": fact_type}
        if self._tx_fabric is not None:
            self._tx_fabric.append(ink)
        elif self.fabric is not None:
            self.fabric.append(ink)
        self.con.execute(
            "INSERT INTO facts (id, fact_type, body_json, ts) VALUES (?, ?, ?, ?)",
            [fid, fact_type, json.dumps(body), utc_now()],
        )
        return fid

    def begin_tx(self) -> None:
        if self._tx_depth == 0:
            self.con.execute("BEGIN")
            self._tx_fabric = []
        self._tx_depth += 1

    def commit_tx(self) -> None:
        if self._tx_depth == 0:
            return
        self._tx_depth -= 1
        if self._tx_depth > 0:
            return
        queued = self._tx_fabric or []
        self._tx_fabric = None
        if queued and self.fabric is not None:
            for ink in queued:
                self.fabric.append(ink)
        self.con.execute("COMMIT")

    def rollback_tx(self) -> None:
        if self._tx_depth == 0:
            return
        self._tx_depth = 0
        self._tx_fabric = None
        self.con.execute("ROLLBACK")

    def idempotent(self, key: str | None) -> str | None:
        if not key:
            return None
        row = self.con.execute(
            "SELECT ledger_tx_id FROM idempotency WHERE idempotency_key = ?",
            [key],
        ).fetchone()
        return row[0] if row else None

    def remember_idempotency(self, key: str, tx_id: str) -> None:
        self.con.execute(
            "INSERT INTO idempotency (idempotency_key, ledger_tx_id) VALUES (?, ?)",
            [key, tx_id],
        )

    def _revoked_ids(self) -> list[str]:
        rows = self.con.execute(
            "SELECT key_id FROM hardware_keys WHERE valid = FALSE"
        ).fetchall()
        return [r[0] for r in rows]

    def seat_for_key(self, key_id: str | None) -> str | None:
        if not key_id:
            return None
        if self.revoked.contains(key_id):
            return None
        row = self.con.execute(
            "SELECT seat_id FROM hardware_keys WHERE key_id = ? AND valid = TRUE",
            [key_id],
        ).fetchone()
        return row[0] if row else None

    def role_for_key(self, key_id: str | None) -> str:
        if not key_id:
            return "official"
        row = self.con.execute(
            "SELECT role FROM hardware_keys WHERE key_id = ? AND valid = TRUE",
            [key_id],
        ).fetchone()
        return (row[0] if row and row[0] else "official") or "official"

    def endorsement_policy(self) -> dict:
        from command_matrix import endorsement_policy

        row = self.con.execute(
            """
            SELECT body_json FROM facts
            WHERE fact_type = 'ZTE.EndorsementPolicy'
            ORDER BY ts DESC, id DESC LIMIT 1
            """
        ).fetchone()
        if row:
            body = json.loads(row[0])
            return endorsement_policy(body)
        policy = endorsement_policy()
        self.append_fact("ZTE.EndorsementPolicy", dict(policy))
        return policy

    def enroll_key(
        self,
        key_id: str,
        seat_id: str,
        precinct_scope: str = "*",
        email: str = "",
        role: str = "official",
        vouched_by: str | None = None,
        may_enroll: str | None = None,
        may_commands: str | None = None,
    ) -> None:
        row = self.con.execute(
            "SELECT key_id FROM hardware_keys WHERE key_id = ?", [key_id]
        ).fetchone()
        if row:
            raise KeyError("duplicate_key")
        scope = (precinct_scope or "*").strip() or "*"
        self.con.execute(
            """
            INSERT INTO hardware_keys
              (key_id, seat_id, valid, enrolled_at, precinct_scope, email, role,
               vouched_by, may_enroll, may_commands)
            VALUES (?, ?, TRUE, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                key_id,
                seat_id,
                utc_now(),
                scope,
                email or None,
                role or "official",
                vouched_by or None,
                may_enroll or None,
                may_commands or None,
            ],
        )

    def precinct_scope(self, key_id: str | None) -> str:
        if not key_id:
            return ""
        row = self.con.execute(
            """
            SELECT precinct_scope FROM hardware_keys
            WHERE key_id = ? AND valid = TRUE
            """,
            [key_id],
        ).fetchone()
        if not row:
            return ""
        return (row[0] or "*").strip() or "*"

    def in_precinct_scope(self, key_id: str | None, precinct_id: str | None) -> bool:
        if not precinct_id:
            return True
        scope = self.precinct_scope(key_id)
        if not scope:
            return False
        if scope == "*":
            return True
        allowed = {p.strip() for p in scope.split(",") if p.strip()}
        return precinct_id in allowed

    def live_key_count(self, seat_id: str) -> int:
        row = self.con.execute(
            "SELECT COUNT(*)::INTEGER FROM hardware_keys WHERE seat_id = ? AND valid = TRUE",
            [seat_id],
        ).fetchone()
        return int(row[0]) if row else 0

    def key_row(self, key_id: str) -> tuple | None:
        return self.con.execute(
            """
            SELECT key_id, seat_id, valid, enrolled_at, revoked_at, revoked_by, reason,
                   precinct_scope, email, role, vouched_by, may_enroll, may_commands
            FROM hardware_keys WHERE key_id = ?
            """,
            [key_id],
        ).fetchone()

    def pack_key(self, row: tuple | None) -> dict | None:
        if row is None:
            return None
        return {
            "key_id": row[0],
            "seat_id": row[1],
            "valid": bool(row[2]),
            "enrolled_at": row[3],
            "revoked_at": row[4],
            "revoked_by": row[5],
            "reason": row[6],
            "precinct_scope": row[7] or "*",
            "email": row[8] or "",
            "role": row[9] or "official",
            "vouched_by": row[10] or None,
            "may_enroll": row[11] or None,
            "may_commands": row[12] or None,
        }

    def key_dict(self, key_id: str | None) -> dict | None:
        if not key_id:
            return None
        return self.pack_key(self.key_row(key_id))

    def list_keys(self) -> list[dict]:
        rows = self.con.execute(
            """
            SELECT key_id, seat_id, valid, enrolled_at, revoked_at, revoked_by, reason,
                   precinct_scope, email, role, vouched_by, may_enroll, may_commands
            FROM hardware_keys ORDER BY enrolled_at
            """
        ).fetchall()
        return [self.pack_key(r) for r in rows if r]

    def revoke_key(self, key_id: str, by: str, reason: str) -> dict:
        row = self.key_row(key_id)
        if row is None:
            raise KeyError("unknown_key")
        seat_id = row[1]
        already = not bool(row[2])
        last = (not already) and self.live_key_count(seat_id) == 1
        if not already:
            self.con.execute(
                """
                UPDATE hardware_keys
                SET valid = FALSE, revoked_at = ?, revoked_by = ?, reason = ?
                WHERE key_id = ?
                """,
                [utc_now(), by, reason, key_id],
            )
            self.revoked.remember(key_id)
        return {"seat_id": seat_id, "already": already, "last_key_for_seat": last}

    def cutoff_at(self) -> str | None:
        row = self.con.execute("SELECT cutoff_at FROM cutoff WHERE id = 1").fetchone()
        return row[0] if row else None

    def freeze_mirror(self, cutoff_at: str) -> None:
        # Freeze the pollbook as it is *now*. Later ledger facts still append;
        # they must not rewrite this cache (gist freeze cutoff).
        self.con.execute("DELETE FROM cutoff WHERE id = 1")
        self.con.execute(
            "INSERT INTO cutoff (id, cutoff_at) VALUES (1, ?)", [cutoff_at]
        )
        self.con.execute("DELETE FROM mirror_frozen")
        self.con.execute(
            """
            INSERT INTO mirror_frozen
            SELECT id, given_name, family_name, precinct_id, valid, created_at
            FROM voters
            """
        )

    def set_cutoff(self, cutoff_at: str) -> str:
        self.freeze_mirror(cutoff_at)
        return self.append_fact("ZTE.RollCutoff", {"cutoff_at": cutoff_at})
