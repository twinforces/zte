"""Published role × command matrix and versioned EndorsementPolicy.

Why a file: m/n and who may issue a command are product data, not a
compiled slogan. Dual Go/Rust load the same JSON.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

MATRIX_PATH = (
    Path(__file__).resolve().parents[2] / "docs" / "contracts" / "command-matrix.json"
)


@lru_cache(maxsize=1)
def load_matrix() -> dict:
    return json.loads(MATRIX_PATH.read_text())


def endorsement_policy(overrides: dict | None = None) -> dict:
    policy = dict(load_matrix()["endorsement_policy"])
    if overrides:
        policy.update({k: overrides[k] for k in ("m", "n", "pending_sla_seconds") if k in overrides})
    return policy


def normalize_role(role: str | None) -> str:
    raw = (role or "official").strip() or "official"
    aliases = load_matrix().get("role_aliases") or {}
    return aliases.get(raw, raw)


def command_spec(name: str) -> dict | None:
    for group in load_matrix()["groups"].values():
        if name in group["commands"]:
            return group
    return None


def in_officialdom(role: str | None) -> bool:
    key = normalize_role(role)
    return key in set(load_matrix().get("officialdom") or ())


def disposition(role: str | None, command: str) -> str | None:
    """Officialdom shares the command default. Outsiders are refuse unless listed."""
    spec = command_spec(command)
    if spec is None:
        return None
    key = normalize_role(role)
    roles = spec.get("roles") or {}
    if key in roles:
        return roles[key]
    if in_officialdom(key):
        return spec.get("default") or "refuse"
    return "refuse"


def legend() -> dict:
    return dict(load_matrix().get("legend") or {})


def emoji_for(cell: str) -> str:
    item = legend().get(cell) or {}
    return str(item.get("emoji") or cell)


def cells() -> dict[str, dict[str, str]]:
    roles = list(load_matrix()["roles"])
    out: dict[str, dict[str, str]] = {}
    for group in load_matrix()["groups"].values():
        for name in group["commands"]:
            out[name] = {role: disposition(role, name) or "refuse" for role in roles}
    return out


def cells_emoji() -> dict[str, dict[str, str]]:
    return {
        name: {role: emoji_for(cell) for role, cell in row.items()}
        for name, row in cells().items()
    }


def query_body(policy: dict | None = None) -> dict:
    pol = endorsement_policy(policy)
    raw = load_matrix()
    return {
        "@type": "ZTE.CommandMatrix",
        "endorsement_policy": pol,
        "cure_policy": dict(raw.get("cure_policy") or {}),
        "legend": legend(),
        "roles": list(raw["roles"]),
        "officialdom": list(raw.get("officialdom") or []),
        "role_origin": dict(raw.get("role_origin") or {}),
        "cells": cells(),
        "cells_emoji": cells_emoji(),
    }
