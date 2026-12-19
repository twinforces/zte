#!/usr/bin/env python3
"""Emit clerk UI field models from the CQRS OpenAPI contract.

SkyControl generated client objects from protobuf via Mako. ZTE's wire is
JSON/OpenAPI. Regenerating this file is how the Create desk tracks server
command and query names plus clerk field enums.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs" / "contracts" / "openapi" / "zte-cqrs.yaml"
OUT = ROOT / "clients" / "web" / "src" / "kvc" / "generatedModels.js"
sys.path.insert(0, str(ROOT / "services" / "registration"))
from nist_catalog import CONTEST_KINDS, REPORTING_UNIT_TYPES  # noqa: E402


def js_list(values: list[str]) -> str:
    inner = ",\n".join(f'  "{v}"' for v in values)
    return "[\n" + inner + ",\n]"


def main() -> None:
    spec = yaml.safe_load(SPEC.read_text())
    commands = spec["paths"]["/commands/{name}"]["post"]["parameters"][0]["schema"][
        "enum"
    ]
    queries = spec["paths"]["/queries/{name}"]["get"]["parameters"][0]["schema"]["enum"]
    kinds = sorted(CONTEST_KINDS)
    units = sorted(REPORTING_UNIT_TYPES)
    text = f"""/** Generated from docs/contracts/openapi/zte-cqrs.yaml. Do not hand-edit. */

export const COMMANDS = {js_list(commands)};

export const QUERIES = {js_list(queries)};

export const CONTEST_KINDS = {js_list(kinds)};

export const REPORTING_UNIT_TYPES = {js_list(units)};

export const MODELS = {{
  DefineParty: {{
    fields: {{
      abbreviation: {{ type: "string", required: true, label: "abbreviation" }},
      name: {{ type: "string", required: true, label: "party name" }},
    }},
  }},
  DefineContest: {{
    fields: {{
      name: {{ type: "string", label: "contest name" }},
      kind: {{ type: "enum", required: true, values: CONTEST_KINDS, label: "kind" }},
      vote_for: {{ type: "number", min: 1, integer: true, label: "votes allowed" }},
    }},
  }},
  DefineReportingUnit: {{
    fields: {{
      Type: {{ type: "enum", required: true, values: REPORTING_UNIT_TYPES, label: "unit type" }},
      name: {{ type: "string", required: true, label: "unit name" }},
    }},
  }},
}};
"""
    OUT.write_text(text)
    print(OUT)


if __name__ == "__main__":
    main()
