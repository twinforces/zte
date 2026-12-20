/** Schema objects for the catalog desk. One list GET, optional Command. */
import { registerSchema } from "grumpy-react";
import { MODELS } from "./kvc/clerkModels.js";
import {
  ADMIN_PATHS,
  COALITION_PATHS,
  CONTEST_PATHS,
  HEADER_PATHS,
  LOCATION_PATHS,
  NAME_PATH,
  OFFICE_PATHS,
  OPTION_PATHS,
  PARTY_PATHS,
  REGISTRATION_PATHS,
  STYLE_PATHS,
  UNIT_PATHS,
  VOTER_PATHS,
  KEY_PATHS,
  PENDING_PATHS,
  PRINTER_PATHS,
  CAPTURE_PATHS,
  PUBLISHED_PATHS,
  EVENT_PATHS,
} from "./requestRepo.js";

function asList(value) {
  if (Array.isArray(value)) return value.filter(Boolean);
  if (value == null || value === "") return undefined;
  return [value];
}

function packContest(model) {
  const voteFor = Number(model.vote_for) || 1;
  return {
    ...model,
    vote_for: voteFor,
    VotesAllowed: voteFor,
    NumberElected: model.NumberElected === "" ? undefined : Number(model.NumberElected) || 1,
    NumberRunoff:
      model.NumberRunoff === "" || model.NumberRunoff == null
        ? undefined
        : Number(model.NumberRunoff),
    SequenceOrder:
      model.SequenceOrder === "" || model.SequenceOrder == null
        ? undefined
        : Number(model.SequenceOrder),
    ElectionDistrictId: model.ElectionDistrictId || undefined,
    PrimaryPartyIds: asList(model.PrimaryPartyIds),
    OtherVoteVariation:
      model.VoteVariation === "other" ? model.OtherVoteVariation : undefined,
    group: model.group || undefined,
  };
}

function packOption(model) {
  const sequence = String(model.sequence || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  return {
    contest_id: model.contest_id,
    name: (model.name || "").trim() || undefined,
    party_id: model.party_id || undefined,
    sequence,
    CandidatePreElectionStatus: model.CandidatePreElectionStatus,
  };
}

registerSchema({
  name: "Party",
  title: "Party",
  request: "ListParties",
  command: "DefineParty",
  fields: MODELS.DefineParty.fields,
  idKey: "abbreviation",
  keyPaths: PARTY_PATHS,
});
registerSchema({
  name: "Contest",
  title: "Contest",
  request: "ListContests",
  command: "DefineContest",
  fields: MODELS.DefineContest.fields,
  idKey: "id",
  keyPaths: CONTEST_PATHS,
  pack: packContest,
});
registerSchema({
  name: "Option",
  title: "Option",
  request: "ListContests",
  command: "DefineOption",
  fields: MODELS.DefineOption.fields,
  idKey: "id",
  keyPaths: OPTION_PATHS,
  extractRows: (body) =>
    (body?.contests || []).flatMap((c) =>
      (c.options || []).map((o) => ({
        ...o,
        contest_id: o.contest_id || c.id,
        sequence: Array.isArray(o.sequence) ? o.sequence.join(",") : o.sequence,
      })),
    ),
  pack: packOption,
});
registerSchema({
  name: "ReportingUnit",
  title: "Reporting unit",
  request: "ListReportingUnits",
  command: "DefineReportingUnit",
  fields: MODELS.DefineReportingUnit.fields,
  idKey: "id",
  keyPaths: UNIT_PATHS,
  inspectPaths: ["id", "Type", NAME_PATH, "valid"],
});
registerSchema({
  name: "Office",
  title: "Office",
  request: "ListOffices",
  command: "DefineOffice",
  fields: MODELS.DefineOffice.fields,
  idKey: "id",
  keyPaths: OFFICE_PATHS,
  empty: "No offices on this ledger. New defines one.",
});
registerSchema({
  name: "ElectionAdministration",
  title: "Election administration",
  request: "ListElectionAdministrations",
  command: "DefineElectionAdministration",
  fields: MODELS.DefineElectionAdministration.fields,
  idKey: "id",
  keyPaths: ADMIN_PATHS,
  empty: "No election administrations on this ledger. New defines one.",
});
registerSchema({
  name: "PollingLocation",
  title: "Polling location",
  request: "ListPollingLocations",
  command: "DefinePollingLocation",
  fields: MODELS.DefinePollingLocation.fields,
  idKey: "id",
  keyPaths: LOCATION_PATHS,
  empty: "No polling locations on this ledger. New defines one.",
});
registerSchema({
  name: "Header",
  title: "Header",
  request: "ListHeaders",
  command: "DefineHeader",
  fields: MODELS.DefineHeader.fields,
  idKey: "id",
  keyPaths: HEADER_PATHS,
  empty: "No headers on this ledger. New defines one.",
});
registerSchema({
  name: "Coalition",
  title: "Coalition",
  request: "ListCoalitions",
  command: "DefineCoalition",
  fields: MODELS.DefineCoalition.fields,
  idKey: "id",
  keyPaths: COALITION_PATHS,
  empty: "No coalitions on this ledger. New defines one.",
  pack: (model) => ({
    name: model.name,
    ContestIds: asList(model.ContestIds),
    PartyIds: asList(model.PartyIds),
  }),
});
registerSchema({
  name: "PartyRegistration",
  title: "Party registration",
  request: "ListPartyRegistrations",
  command: "RecordPartyRegistration",
  fields: MODELS.RecordPartyRegistration.fields,
  idKey: "id",
  keyPaths: REGISTRATION_PATHS,
  empty: "No party-registration counts on this ledger. New records one.",
});
registerSchema({
  name: "BallotDesign",
  title: "Ballot design",
  request: "ListBallotStyles",
  command: "PublishBallotDefinition",
  fields: MODELS.PublishBallotDefinition.fields,
  idKey: "precinct_id",
  keyPaths: STYLE_PATHS,
  inspectPaths: [
    "precinct_id",
    "ballot_style_id",
    {
      key: "contests",
      title: "contest ids",
      fallback: (row) =>
        (row.assignments || []).map((a) => a.contest_id).join(", ") || "none",
    },
  ],
  editPaths: [
    "precinct_id",
    "party_id",
    "ShortEdge",
    "LongEdge",
    "MeasurementUnit",
    "Orientation",
    "SelectionCaptureMethod",
    "Manufacturer",
    "Application",
  ],
  extractRows: (body) =>
    (body?.styles || []).map((s) => ({
      ...s,
      contest_count: (s.assignments || []).length,
    })),
  empty: "No precinct styles yet. Assign contests on Create, then publish here.",
  saveLabel: "Publish definition",
  pack: (model) => ({
    precinct_id: model.precinct_id,
    party_id: model.party_id || undefined,
    BallotFormat: {
      "@type": "BallotDefinition.BallotFormat",
      ShortEdge: Number(model.ShortEdge),
      LongEdge: Number(model.LongEdge),
      MeasurementUnit: model.MeasurementUnit || "in",
      Orientation: model.Orientation || "portrait",
      SelectionCaptureMethod: model.SelectionCaptureMethod || "omr",
      Manufacturer: model.Manufacturer || undefined,
      Application: model.Application || undefined,
    },
  }),
});
registerSchema({
  name: "Voter",
  title: "Voter",
  request: "ListVoters",
  idKey: "id",
  keyPaths: VOTER_PATHS,
  inspectPaths: [...VOTER_PATHS, "created_at", "valid"],
  empty: "No voter records on this ledger.",
});
registerSchema({
  name: "HardwareKey",
  title: "Hardware key",
  request: "ListHardwareKeys",
  idKey: "key_id",
  keyPaths: KEY_PATHS,
  inspectPaths: [
    ...KEY_PATHS,
    "enrolled_at",
    "revoked_at",
    "revoked_by",
    "reason",
  ],
  empty: "No hardware keys enrolled.",
});
registerSchema({
  name: "PendingProposal",
  title: "Pending proposal",
  request: "ListPendingProposals",
  idKey: "id",
  keyPaths: PENDING_PATHS,
  inspectPaths: [
    ...PENDING_PATHS,
    {
      key: "signed_seat_ids",
      title: "signed seats",
      fallback: (row) => (row.signed_seat_ids || []).join(", ") || "none",
    },
    {
      key: "body",
      title: "body",
      fallback: (row) =>
        row.body == null ? "" : JSON.stringify(row.body),
    },
  ],
  empty: "No pending 3-of-5 proposals.",
});
registerSchema({
  name: "Printer",
  title: "Printer",
  request: "ListPrinters",
  idKey: "id",
  keyPaths: PRINTER_PATHS,
  empty: "No printers on this registration print driver.",
});
registerSchema({
  name: "Capture",
  title: "Capture",
  request: "ListCaptures",
  idKey: "png_sha256",
  keyPaths: CAPTURE_PATHS,
  inspectPaths: [
    ...CAPTURE_PATHS,
    "content_type",
    "object_store_id",
    "actor_key_id",
  ],
  empty: "No captures on the capture service. Start capture on :8001.",
});
registerSchema({
  name: "PublishedBallot",
  title: "Published ballot",
  request: "ListPublishedBallotDefinitions",
  idKey: "id",
  keyPaths: PUBLISHED_PATHS,
  empty: "No published ballot definitions yet.",
});
registerSchema({
  name: "ElectionEvent",
  title: "Election event",
  request: "ElectionEventLog",
  idKey: "id",
  keyPaths: EVENT_PATHS,
  inspectPaths: [
    ...EVENT_PATHS,
    "Sequence",
    "Severity",
    "Details",
    "valid",
    "created_at",
  ],
  empty: "No election events on this ledger.",
});
