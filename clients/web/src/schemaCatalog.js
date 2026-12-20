/** Schema objects for the catalog desk. One list GET, one field map, one Command. */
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
});
registerSchema({
  name: "ElectionAdministration",
  title: "Election administration",
  request: "ListElectionAdministrations",
  command: "DefineElectionAdministration",
  fields: MODELS.DefineElectionAdministration.fields,
  idKey: "id",
  keyPaths: ADMIN_PATHS,
});
registerSchema({
  name: "PollingLocation",
  title: "Polling location",
  request: "ListPollingLocations",
  command: "DefinePollingLocation",
  fields: MODELS.DefinePollingLocation.fields,
  idKey: "id",
  keyPaths: LOCATION_PATHS,
});
registerSchema({
  name: "Header",
  title: "Header",
  request: "ListHeaders",
  command: "DefineHeader",
  fields: MODELS.DefineHeader.fields,
  idKey: "id",
  keyPaths: HEADER_PATHS,
});
registerSchema({
  name: "Coalition",
  title: "Coalition",
  request: "ListCoalitions",
  command: "DefineCoalition",
  fields: MODELS.DefineCoalition.fields,
  idKey: "id",
  keyPaths: COALITION_PATHS,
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
});
registerSchema({
  name: "BallotStyle",
  title: "Ballot style",
  request: "ListBallotStyles",
  fields: MODELS.AssignStyleContest.fields,
  idKey: "precinct_id",
  keyPaths: STYLE_PATHS,
  inspectPaths: STYLE_PATHS,
});
