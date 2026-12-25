#!/usr/bin/env python3
"""Emit clerk UI *base* field models from the CQRS OpenAPI contract.

Generation-gap: this script only overwrites `generatedModels.js`
(names, enums, types). Clerk copy lives in `clerkModels.js` and is
never written here. ZTE's wire is JSON/OpenAPI.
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
      column_break: {{ type: "boolean" }},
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
      rotation_index: {{ type: "number", min: 0, integer: true }},
      split_of: {{ type: "string" }},
    }},
  }},
  DefineOffice: {{
    fields: {{
      name: {{ type: "string", required: true }},
      ElectionDistrictId: {{ type: "string" }},
      IsPartisan: {{ type: "boolean" }},
      FilingDeadline: {{ type: "string" }},
    }},
  }},
  DefineElectionAdministration: {{
    fields: {{
      name: {{ type: "string" }},
      email: {{ type: "string" }},
      phone: {{ type: "string" }},
    }},
  }},
  DefinePollingLocation: {{
    fields: {{
      name: {{ type: "string", required: true }},
      Type: {{ type: "enum", values: REPORTING_UNIT_TYPES }},
    }},
  }},
  DefineHeader: {{
    fields: {{
      name: {{ type: "string", required: true }},
    }},
  }},
  DefineCoalition: {{
    fields: {{
      name: {{ type: "string", required: true }},
      ContestIds: {{ type: "string" }},
      PartyIds: {{ type: "string" }},
    }},
  }},
  RecordPartyRegistration: {{
    fields: {{
      Count: {{ type: "number", required: true, integer: true, min: 0 }},
      PartyId: {{ type: "string", required: true }},
      GpUnitId: {{ type: "string" }},
    }},
  }},
  PublishBallotDefinition: {{
    fields: {{
      precinct_id: {{ type: "string", required: true }},
      party_id: {{ type: "string" }},
      ShortEdge: {{ type: "number", required: true }},
      LongEdge: {{ type: "number", required: true }},
      MeasurementUnit: {{
        type: "enum",
        required: true,
        values: ["in", "mm", "pt", "pc"],
      }},
      Orientation: {{
        type: "enum",
        required: true,
        values: ["portrait", "landscape"],
      }},
      SelectionCaptureMethod: {{
        type: "enum",
        required: true,
        values: ["omr", "mcdf"],
      }},
      Manufacturer: {{ type: "string" }},
      Application: {{ type: "string" }},
    }},
  }},
}};
"""
    OUT.write_text(text)
    print(OUT)


if __name__ == "__main__":
    main()
