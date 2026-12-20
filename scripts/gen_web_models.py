#!/usr/bin/env python3
"""Emit clerk UI *base* field models from the CQRS OpenAPI contract.

SkyControl used the generation-gap pattern: protobuf/Mako wrote
`FooBase.coffee` (do not hand-edit); `Foo.coffee` was generated once and
kept clerk labels, help, and overrides. ZTE's wire is JSON/OpenAPI.
This script only overwrites `generatedModels.js` (names, enums, types).
Clerk copy lives in `clerkModels.js` and is never written here.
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
    text = f"""/** Generated from docs/contracts/openapi/zte-cqrs.yaml. Do not hand-edit.
 * Clerk labels, placeholders, and help live in clerkModels.js (generation gap).
 */

export const COMMANDS = {js_list(commands)};

export const QUERIES = {js_list(queries)};

export const CONTEST_KINDS = {js_list(kinds)};

export const REPORTING_UNIT_TYPES = {js_list(units)};

/** Contract types only. Help text belongs on the clerk subclass. */
export const GENERATED_MODELS = {{
  DefineParty: {{
    fields: {{
      abbreviation: {{ type: "string", required: true }},
      name: {{ type: "string", required: true }},
    }},
  }},
  DefineContest: {{
    fields: {{
      name: {{ type: "string" }},
      kind: {{ type: "enum", required: true, values: CONTEST_KINDS }},
      vote_for: {{ type: "number", min: 1, integer: true }},
      VoteVariation: {{ type: "enum" }},
      OtherVoteVariation: {{ type: "string" }},
      NumberElected: {{ type: "number", min: 1, integer: true }},
      NumberRunoff: {{ type: "number", min: 0, integer: true }},
      SequenceOrder: {{ type: "number", min: 0, integer: true }},
      ElectionDistrictId: {{ type: "string" }},
      PrimaryPartyIds: {{ type: "enum" }},
      group: {{ type: "string" }},
      HasRotation: {{ type: "boolean" }},
      write_in: {{ type: "boolean" }},
      break_before: {{ type: "boolean" }},
      keep_together: {{ type: "boolean" }},
      divider_after: {{ type: "boolean" }},
    }},
  }},
  DefineReportingUnit: {{
    fields: {{
      Type: {{ type: "enum", required: true, values: REPORTING_UNIT_TYPES }},
      name: {{ type: "string", required: true }},
    }},
  }},
  DefineOption: {{
    fields: {{
      contest_id: {{ type: "string" }},
      name: {{ type: "string" }},
      party_id: {{ type: "enum" }},
      sequence: {{ type: "string" }},
      CandidatePreElectionStatus: {{
        type: "enum",
        required: true,
        values: ["filed", "qualified", "withdrawn"],
      }},
    }},
  }},
  AssignStyleContest: {{
    fields: {{
      precinct_id: {{ type: "string", required: true }},
    }},
  }},
}};
"""
    OUT.write_text(text)
    print(OUT)


if __name__ == "__main__":
    main()
