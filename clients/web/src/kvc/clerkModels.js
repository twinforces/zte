/**
 * Generation-gap subclass. Regenerating generatedModels.js must not wipe this.
 * https://en.wikipedia.org/wiki/Generation_gap_(software)
 *
 * GENERATED_MODELS holds wire types. This file adds clerk labels, placeholders,
 * subText, and info bubbles the way SkyControl MessageTemplate.coffee did.
 */
import { GENERATED_MODELS } from "./generatedModels.js";
import { VOTE_VARIATIONS } from "../vriForm.js";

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
      VoteVariation: {
        label: "vote variation",
        values: VOTE_VARIATIONS,
        required: true,
        subText: "How this contest is counted (NIST VoteVariation).",
        infoTitle: "Vote variation",
        infoContent:
          "n-of-m is the usual Oregon office. other needs OtherVoteVariation. Counting rules are not layout.",
      },
      OtherVoteVariation: {
        label: "other vote variation",
        placeholder: "describe the method",
        subText: "Required when vote variation is other.",
        infoTitle: "Other vote variation",
        infoContent:
          "Free text for a method that is not one of the NIST enumerations. Leave blank unless VoteVariation is other.",
      },
      NumberElected: {
        label: "number elected",
        placeholder: "1",
        subText: "How many winners this contest seats.",
        infoTitle: "Number elected",
        infoContent: "NIST NumberElected. Usually 1. At-large seats can be more.",
      },
      NumberRunoff: {
        label: "number runoff",
        placeholder: "0",
        subText: "How many advance if this contest has a runoff. Blank means none.",
        infoTitle: "Number runoff",
        infoContent:
          "NIST NumberRunoff. Leave blank when there is no runoff. Existence of the contest is still the server.",
      },
      SequenceOrder: {
        label: "sequence order",
        placeholder: "0",
        subText: "Catalog order on the style. Blank lets the server assign.",
        infoTitle: "Sequence order",
        infoContent:
          "NIST SequenceOrder. A form integer, not a proof that the contest is on a precinct style.",
      },
      ElectionDistrictId: {
        label: "election district id",
        placeholder: "district id",
        subText: "Reporting unit this contest is scoped to, if any.",
        infoTitle: "Election district",
        infoContent:
          "Pointer to a reporting unit. Whether that id exists is a server check, including units queued in this same Submit.",
      },
      PrimaryPartyIds: {
        label: "closed primary party",
        includeBlank: true,
        emptyLabel: "open primary / no party filter",
        subText: "Oregon closed primary: which party’s ballot this race is on.",
        infoTitle: "Primary party",
        infoContent:
          "NIST PrimaryPartyIds, one party on this form. Blank is an open race. The party must exist in this Submit or already on the ledger.",
      },
      group: {
        label: "group label",
        placeholder: "optional group",
        subText: "Optional heading that keeps related contests together on a face.",
        infoTitle: "Group",
        infoContent:
          "Layout courtesy for the letter. Not a NIST contest id and not a party.",
      },
      HasRotation: {
        label: "Has rotation",
        subText: "Candidate order rotates across styles.",
        infoTitle: "Has rotation",
        infoContent:
          "NIST HasRotation. Rotation is a style fact, not a different contest.",
      },
      write_in: {
        label: "Allow write-in",
        subText: "This contest accepts a write-in occupancy.",
        infoTitle: "Write-in",
        infoContent:
          "Write-in is an occupancy, not OCR of handwriting. The mark is the fact.",
      },
      break_before: {
        label: "Start on a new sheet",
        subText: "Force this contest onto the next letter page.",
        infoTitle: "Break before",
        infoContent:
          "Layout hint for BallotFormat. Does not create a new contest on the ledger.",
      },
      keep_together: {
        label: "Keep contest together",
        subText: "Do not split this contest across pages if it fits.",
        infoTitle: "Keep together",
        infoContent: "Layout hint. The contest is still one catalog row.",
      },
      divider_after: {
        label: "Divider after",
        subText: "Draw a rule after this contest on the face.",
        infoTitle: "Divider after",
        infoContent: "Layout courtesy. Not a NIST contest kind.",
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
  DefineOption: {
    fields: {
      contest_id: {
        label: "contest id",
        placeholder: "contest id or draft:…",
        subText: "Ledger id, or draft:key for a contest still in this Submit.",
        infoTitle: "Contest id",
        infoContent:
          "Click a contest in the list to bind this option. Existence of that contest is a server check, including contests in this same graph.",
      },
      name: {
        label: "option name",
        placeholder: "option name, or blank for a clone name",
        subText: "Candidate or measure choice as printed. Blank can take NextCloneName.",
        infoTitle: "Option name",
        infoContent:
          "Comic clone names are a lab courtesy. The option is a ledger fact after Submit, not this string.",
      },
      party_id: {
        label: "party",
        includeBlank: true,
        emptyLabel: "no party / measure",
        subText: "Party this candidate is listed under, if any.",
        infoTitle: "Option party",
        infoContent:
          "Pointer into this election’s party catalog. Measures leave this blank. Existence of the party is the server.",
      },
      sequence: {
        label: "emoji sequence",
        placeholder: "party,candidate",
        subText: "Comma-separated glyphs: party then candidate (or one glyph for a measure).",
        infoTitle: "Sequence",
        infoContent:
          "Lab occupancy marks, not a real vendor mark channel. Split on commas when Submit packs the option.",
      },
      CandidatePreElectionStatus: {
        label: "pre-election status",
        subText: "NIST CandidatePreElectionStatus.",
        infoTitle: "Candidate status",
        infoContent:
          "filed, qualified, or withdrawn. Withdrawn is still a fact; we do not hard-delete the option.",
      },
    },
  },
  AssignStyleContest: {
    fields: {
      precinct_id: {
        label: "Precinct style",
        placeholder: "p1",
        subText: "Reporting-unit id this contest is assigned to.",
        infoTitle: "Precinct style",
        infoContent:
          "Put on this precinct queues AssignStyleContest. The unit must exist in this Submit or already on the ledger.",
      },
    },
  },
};

export function mergeModels(generated, clerk) {
  const out = {};
  const names = new Set([
    ...Object.keys(generated || {}),
    ...Object.keys(clerk || {}),
  ]);
  for (const name of names) {
    const model = generated?.[name] || { fields: {} };
    const extra = clerk?.[name] || {};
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
