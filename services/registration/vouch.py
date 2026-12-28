"""Named vouch: who said this key exists. Matrix is the ceiling; the vouch is the subset."""

from __future__ import annotations

from typing import Any

from command_matrix import cells, disposition, load_matrix, normalize_role


class VouchError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}|{message}")
        self.code = code
        self.message = message


def parse_names(raw: Any) -> list[str] | None:
    """None / omit / blank → None (full ceiling or no enroll grant). List or comma text otherwise."""
    if raw is None:
        return None
    if isinstance(raw, (list, tuple)):
        names = [str(x).strip() for x in raw if str(x).strip()]
        return names
    text = str(raw).strip()
    if not text:
        return None
    return [p.strip() for p in text.split(",") if p.strip()]


def join_names(names: list[str] | None) -> str | None:
    if names is None:
        return None
    return ",".join(names)


def parse_scope(raw: str | None) -> str:
    text = (raw or "*").strip() or "*"
    return text


def scope_subset(child: str, parent: str) -> bool:
    c = parse_scope(child)
    p = parse_scope(parent)
    if p == "*":
        return True
    if c == "*":
        return False
    allowed = {x.strip() for x in p.split(",") if x.strip()}
    need = {x.strip() for x in c.split(",") if x.strip()}
    return bool(need) and need <= allowed


def commands_ceiling(role: str | None) -> set[str]:
    key = normalize_role(role)
    out: set[str] = set()
    for name, row in cells().items():
        cell = row.get(key) or disposition(key, name)
        if cell and cell != "refuse":
            out.add(name)
    return out


def effective_commands(role: str | None, may_commands: list[str] | None) -> set[str]:
    ceiling = commands_ceiling(role)
    if may_commands is None:
        return ceiling
    return {n for n in may_commands if n in ceiling}


def all_roles() -> list[str]:
    return list(load_matrix()["roles"])


def is_gov_root(row: dict | None) -> bool:
    if not row:
        return False
    return (
        str(row.get("seat_id") or "") == "gov"
        and not str(row.get("vouched_by") or "").strip()
        and bool(row.get("valid", True))
    )


def enroll_roles_for(row: dict | None) -> set[str]:
    if not row or not row.get("valid", True):
        return set()
    granted = parse_names(row.get("may_enroll"))
    if granted is None:
        if is_gov_root(row):
            return set(all_roles())
        return set()
    return set(granted)


def check_vouch(actor: dict, body: dict) -> dict[str, Any]:
    """Return normalized child fields or raise VouchError."""
    if not actor or not actor.get("valid", True):
        raise VouchError("unknown_actor", "actor_key_id is not an enrolled seat")
    child_id = str(body.get("key_id") or "").strip()
    if not child_id:
        raise VouchError("missing_field", "body.key_id required")
    role = str(body.get("role") or "official").strip() or "official"
    scope = parse_scope(body.get("precinct_scope"))
    may_enroll = parse_names(body.get("may_enroll"))
    may_commands = parse_names(body.get("may_commands"))
    allowed_roles = enroll_roles_for(actor)
    if role not in allowed_roles:
        raise VouchError("cannot_enroll", f"actor cannot vouch for role {role}")
    if not scope_subset(scope, str(actor.get("precinct_scope") or "*")):
        raise VouchError("scope_widen", "child precinct_scope must be a subset of the voucher")
    actor_cmds = effective_commands(actor.get("role"), parse_names(actor.get("may_commands")))
    child_ceiling = commands_ceiling(role)
    if may_commands is not None:
        extra = [n for n in may_commands if n not in actor_cmds or n not in child_ceiling]
        if extra:
            raise VouchError("command_widen", "may_commands must be a subset of voucher and role ceiling")
    actor_enroll = enroll_roles_for(actor)
    if may_enroll is not None:
        extra_r = [r for r in may_enroll if r not in actor_enroll]
        if extra_r:
            raise VouchError("enroll_widen", "may_enroll must be a subset of the voucher's may_enroll")
        if "official" in may_enroll and not is_gov_root(actor):
            raise VouchError("enroll_widen", "only the government root may delegate official enroll")
    return {
        "key_id": child_id,
        "role": role,
        "precinct_scope": scope,
        "may_enroll": may_enroll,
        "may_commands": may_commands,
        "vouched_by": actor.get("key_id"),
        "email": str(body.get("email") or "").strip(),
    }


def command_granted(row: dict | None, command: str) -> bool:
    if not row or not row.get("valid", True):
        return False
    return command in effective_commands(row.get("role"), parse_names(row.get("may_commands")))
