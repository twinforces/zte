/**
 * Generation-gap subclass. Regenerating generatedModels.js must not wipe this.
 * https://en.wikipedia.org/wiki/Generation_gap_(software)
 *
 * GENERATED_MODELS holds wire types. This file adds clerk labels, placeholders,
 * subText, and info bubbles.
 */
import { mergeModels } from "grumpy-react";
import { GENERATED_MODELS } from "./generatedModels.js";
import { VOTE_VARIATIONS } from "../vriForm.js";

export const CLERK_FIELDS = {
  RegisterVoter: {
    fields: {
      precinct_id: {
        request: "ListReportingUnits",
        label: "precinct",
        subText: "Pick a precinct reporting unit. Do not paste the id.",
        infoTitle: "Precinct",
        infoContent:
          "The roll stores the reporting-unit id. County and city units stay out of this picker. Existence is a server check.",
      },
    },
  },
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
        default: "candidate_office",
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
        request: "ListReportingUnits",
        label: "election district",
        placeholder: "district id",
        subText: "Reporting unit this contest is scoped to, if any. Pick from the catalog.",
        infoTitle: "Election district",
        infoContent:
          "Pointer to a reporting unit. Whether that id exists is a server check, including units queued in this same Submit.",
      },
      PrimaryPartyIds: {
        request: "ListParties",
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
        default: true,
        subText: "Do not split this contest across leftover column space if it fits.",
        infoTitle: "Keep together",
        infoContent: "Layout hint. The contest is still one catalog row.",
      },
      column_break: {
        label: "Start in a new column",
        subText: "Start this contest in the right column. No-op if packing is already there.",
        infoTitle: "Column break",
        infoContent:
          "Designer hint for two-column packing. Moves left to right. Does not start a sheet; use break before for that.",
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
        default: "precinct",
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
        request: "ListContests",
        label: "contest",
        placeholder: "contest id or draft:…",
        subText: "Pick a contest from the catalog, including drafts in this Submit.",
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
        request: "ListParties",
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
        default: "qualified",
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
        request: "ListReportingUnits",
        label: "Precinct style",
        placeholder: "p1",
        subText: "Reporting unit this contest is assigned to. Pick from the catalog.",
        infoTitle: "Precinct style",
        infoContent:
          "Put on this precinct queues AssignStyleContest. The unit must exist in this Submit or already on the ledger.",
      },
      rotation_index: {
        label: "rotation index",
        placeholder: "0",
        subText: "Rotate option order this many slots on this style. 0 is catalog order.",
        infoTitle: "Ballot rotation",
        infoContent:
          "Style hint, not a second contest. NIST HasRotation says the office rotates; this n is the offset for this split.",
      },
      split_of: {
        request: "ListReportingUnits",
        label: "split of",
        placeholder: "p1",
        subText: "Parent precinct when this style is a split.",
        infoTitle: "Split precinct",
        infoContent:
          "A split is another style of the same parent geography. Paper still names this style id.",
      },
    },
  },
  DefineOffice: {
    fields: {
      name: {
        label: "office name",
        placeholder: "Mayor",
        subText: "NIST Office name for this election.",
        infoTitle: "Office",
        infoContent: "Catalog office. Existence is the Command, not this string.",
      },
      ElectionDistrictId: {
        request: "ListReportingUnits",
        label: "election district",
        subText: "Reporting unit this office is scoped to, if any.",
        infoTitle: "Office district",
        infoContent: "Pointer to a reporting unit already on the ledger or in this graph.",
      },
      IsPartisan: {
        label: "Partisan",
        subText: "This office is contested along party lines.",
      },
      FilingDeadline: {
        label: "filing deadline",
        placeholder: "2026-03-10",
        subText: "Last day to file for this office, if any.",
      },
    },
  },
  DefineElectionAdministration: {
    fields: {
      name: {
        label: "office name",
        placeholder: "Lane County Elections",
        subText: "Clerk or elections office contact name.",
      },
      email: {
        label: "email",
        placeholder: "elections@example.gov",
        subText: "Public contact mailbox.",
      },
      phone: {
        label: "phone",
        placeholder: "541-555-0100",
        subText: "Public contact number.",
      },
    },
  },
  DefinePollingLocation: {
    fields: {
      name: {
        label: "location name",
        placeholder: "City Hall",
        subText: "Polling place or drop site as clerks list it.",
      },
      Type: {
        label: "unit type",
        default: "polling-place",
        subText: "Usually polling-place or drop-box.",
      },
    },
  },
  DefineHeader: {
    fields: {
      name: {
        label: "header",
        placeholder: "City of Florence",
        subText: "Ballot header text for a group of contests.",
      },
    },
  },
  DefineCoalition: {
    fields: {
      name: {
        label: "coalition name",
        placeholder: "Working Families",
        subText: "Named slate of contests and parties.",
      },
      ContestIds: {
        request: "ListContests",
        multiple: true,
        label: "contests",
        subText: "Contests this coalition covers.",
      },
      PartyIds: {
        request: "ListParties",
        multiple: true,
        label: "parties",
        subText: "Parties in this coalition.",
      },
    },
  },
  RecordPartyRegistration: {
    fields: {
      Count: {
        label: "count",
        placeholder: "0",
        subText: "How many voters are listed with this party in the unit.",
      },
      PartyId: {
        request: "ListParties",
        label: "party",
        subText: "Party abbreviation from this election’s catalog.",
      },
      GpUnitId: {
        request: "ListReportingUnits",
        label: "geography",
        subText: "Reporting unit this count is for, if scoped.",
      },
    },
  },
  PublishBallotDefinition: {
    fields: {
      precinct_id: {
        request: "ListReportingUnits",
        label: "precinct style",
        placeholder: "p1",
        subText: "Reporting unit whose contest list this definition freezes.",
        infoTitle: "Precinct style",
        infoContent:
          "ListBallotStyles is one row per precinct with assignments. Publish snapshots that style, not a voter U.",
      },
      party_id: {
        request: "ListParties",
        includeBlank: true,
        emptyLabel: "all assigned / open",
        label: "closed primary party",
        subText: "Affiliation filter for Oregon closed primaries. Blank is all assigned contests.",
      },
      ShortEdge: {
        label: "short edge",
        default: 8.5,
        subText: "BallotFormat short edge.",
      },
      LongEdge: {
        label: "long edge",
        default: 11,
        subText: "BallotFormat long edge.",
      },
      MeasurementUnit: {
        label: "unit",
        default: "in",
        subText: "NIST MeasurementUnit for the edges.",
      },
      Orientation: {
        label: "orientation",
        default: "portrait",
        subText: "Letter portrait is the usual Oregon face.",
      },
      SelectionCaptureMethod: {
        label: "capture method",
        default: "omr",
        subText: "How marks on this format are captured.",
      },
      Manufacturer: {
        label: "manufacturer",
        placeholder: "optional",
        subText: "BallotFormat Manufacturer, if any.",
      },
      Application: {
        label: "application",
        default: "ZTE",
        subText: "BallotFormat Application.",
      },
    },
  },
};

export { mergeModels };

export const MODELS = mergeModels(GENERATED_MODELS, CLERK_FIELDS);
