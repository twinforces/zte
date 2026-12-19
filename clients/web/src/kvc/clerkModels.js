/**
 * Generation-gap subclass. Regenerating generatedModels.js must not wipe this.
 * https://en.wikipedia.org/wiki/Generation_gap_(software)
 *
 * GENERATED_MODELS holds wire types. This file adds clerk labels, placeholders,
 * subText, and info bubbles the way SkyControl MessageTemplate.coffee did.
 */
import { GENERATED_MODELS } from "./generatedModels.js";

export const CLERK_FIELDS = {
  DefineParty: {
    fields: {
      abbreviation: {
        label: "abbreviation",
        placeholder: "DEM",
        subText: "Short id for this election’s party catalog.",
        infoTitle: "Party abbreviation",
        infoContent:
          "This election’s qualified-party id, not a national party code. Oregon closed primaries key off these ids.",
      },
      name: {
        label: "party name",
        placeholder: "Democratic",
        subText: "Name printed next to the abbreviation on clerk lists.",
        infoTitle: "Party name",
        infoContent:
          "Human label for this catalog row. Existence of the party is a ledger fact after Submit, not this string.",
      },
    },
  },
  DefineContest: {
    fields: {
      name: {
        label: "contest name",
        placeholder: "Mayor",
        subText: "Ballot title, or blank for a poem-line measure.",
        infoTitle: "Contest name",
        infoContent:
          "Candidate offices need a title. Measures may take a poem line from NextMeasureLine. Empty title is a form check; whether the contest exists is the server’s job.",
      },
      kind: {
        label: "kind",
        subText: "NIST contest kind for this row.",
        infoTitle: "Contest kind",
        infoContent:
          "candidate_office is a race. Other kinds are measures and catalog rows. Kind is an enum from the generated NIST list.",
      },
      vote_for: {
        label: "votes allowed",
        placeholder: "1",
        rightLabel: "choices",
        subText: "How many marks this contest permits (integer, at least 1).",
        infoTitle: "Votes allowed",
        infoContent:
          "Maps to VotesAllowed. n-of-m uses this n. Not a GIS or layout field.",
      },
    },
  },
  DefineReportingUnit: {
    fields: {
      Type: {
        label: "unit type",
        subText: "NIST geography class for this unit.",
        infoTitle: "Reporting unit type",
        infoContent:
          "Precinct, district, drop box, and the rest of the NIST reporting-unit types. Pick-one from the generated list.",
      },
      name: {
        label: "unit name",
        placeholder: "Precinct 1",
        subText: "Name clerks see in style assignment.",
        infoTitle: "Reporting unit name",
        infoContent:
          "Label for this geography. Ids are assigned on Submit. Pointing at a unit that does not exist is a server check.",
      },
    },
  },
};

export function mergeModels(generated, clerk) {
  const out = {};
  for (const [name, model] of Object.entries(generated || {})) {
    const extra = clerk[name] || {};
    const fields = {};
    for (const [fname, field] of Object.entries(model.fields || {})) {
      fields[fname] = { ...field, ...(extra.fields?.[fname] || {}) };
    }
    for (const [fname, field] of Object.entries(extra.fields || {})) {
      if (!(fname in fields)) fields[fname] = { ...field };
    }
    out[name] = { ...model, ...extra, fields };
  }
  return out;
}

export const MODELS = mergeModels(GENERATED_MODELS, CLERK_FIELDS);
