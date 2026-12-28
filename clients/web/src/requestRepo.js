/** Named list GETs for to-one (and to-many) catalog pointers.
 * Register once. Fields store the name. Popups look it up.
 */
import { registerRequest } from "grumpy-react";

export const NAME_PATH = {
  key: "name",
  path: "Name.Text.@0.Value",
  title: "name",
  fallback: (row) =>
    row.name || (typeof row.Name === "string" ? row.Name : "") || row.Number || row.id,
};

export const UNIT_PATHS = ["Type", NAME_PATH];
export const PARTY_PATHS = ["abbreviation", "name"];
export const CONTEST_PATHS = [
  "kind",
  {
    key: "name",
    path: "name",
    title: "name",
    fallback: (c) => c.name || c.kind,
  },
  "id",
];
export const STYLE_PATHS = [
  "precinct_id",
  { key: "ballot_style_id", title: "style id" },
  {
    key: "contests",
    title: "contests",
    fallback: (row) =>
      row.contest_count != null
        ? String(row.contest_count)
        : String((row.assignments || []).length),
  },
];
export const OPTION_PATHS = ["contest_id", "name", "party_id"];
export const OFFICE_PATHS = [NAME_PATH, "ElectionDistrictId", "IsPartisan"];
export const ADMIN_PATHS = ["name", "email", "phone"];
export const LOCATION_PATHS = ["Type", NAME_PATH];
export const HEADER_PATHS = [NAME_PATH];
export const COALITION_PATHS = [NAME_PATH];
export const REGISTRATION_PATHS = ["PartyId", "Count", "GpUnitId"];
export const VOTER_PATHS = [
  "id",
  { key: "given_name", title: "given name" },
  { key: "family_name", title: "family name" },
  { key: "precinct_id", title: "precinct" },
  {
    key: "residence",
    title: "residence",
    fallback: (r) => {
      const a = r.Voter?.ResidenceAddress;
      if (!a) return "";
      return `${a.CompleteAddressNumber || ""} ${a.CompleteStreetName || ""}`.trim();
    },
  },
  {
    key: "status",
    path: "VoterStatus",
    title: "status",
    fallback: (r) => (r.valid === false ? "removed" : r.VoterStatus || "active"),
  },
];
export const KEY_PATHS = [
  "key_id",
  "seat_id",
  "valid",
  "email",
  "role",
  { key: "precinct_scope", title: "scope" },
  { key: "vouched_by", title: "vouched by" },
  { key: "may_enroll", title: "may enroll" },
  { key: "may_commands", title: "may commands" },
];
export const PENDING_PATHS = [
  "id",
  { key: "command_name", title: "command" },
  "status",
  "signatures",
  "m",
  { key: "created_at", title: "created" },
];
export const PRINTER_PATHS = ["id", "name", "uri", "airprint"];
export const CAPTURE_PATHS = [
  { key: "png_sha256", title: "png sha256" },
  { key: "device_id", title: "device" },
  { key: "scanner_role", title: "role" },
  "pair_id",
  { key: "captured_at", title: "captured" },
];
export const PUBLISHED_PATHS = [
  "precinct_id",
  { key: "ballot_style_id", title: "style" },
  { key: "page_count", title: "pages" },
  { key: "yaml_sha256", title: "yaml sha256" },
  { key: "published_at", title: "published" },
];
export const EVENT_PATHS = [
  "id",
  "Type",
  "Disposition",
  { key: "TimeStamp", title: "when" },
  { key: "Description", title: "description" },
  { key: "UserId", title: "who" },
];

function items(body) {
  return (body?.items || []).filter((row) => row.valid !== false);
}

registerRequest({
  name: "ListReportingUnits",
  idKey: "id",
  keyPaths: UNIT_PATHS,
  extractRows: (body) => (body?.items || []).filter((u) => u.valid !== false),
});
registerRequest({
  name: "ListParties",
  idKey: "abbreviation",
  keyPaths: PARTY_PATHS,
  extractRows: (body) => (body?.parties || []).filter((p) => p.valid !== false),
});
registerRequest({
  name: "ListContests",
  idKey: "id",
  keyPaths: CONTEST_PATHS,
  extractRows: (body) => body?.contests || [],
});
registerRequest({
  name: "ListBallotStyles",
  idKey: "precinct_id",
  keyPaths: STYLE_PATHS,
  extractRows: (body) => body?.styles || [],
});
registerRequest({
  name: "ListOffices",
  idKey: "id",
  keyPaths: OFFICE_PATHS,
  extractRows: items,
});
registerRequest({
  name: "ListElectionAdministrations",
  idKey: "id",
  keyPaths: ADMIN_PATHS,
  extractRows: items,
});
registerRequest({
  name: "ListPollingLocations",
  idKey: "id",
  keyPaths: LOCATION_PATHS,
  extractRows: items,
});
registerRequest({
  name: "ListHeaders",
  idKey: "id",
  keyPaths: HEADER_PATHS,
  extractRows: items,
});
registerRequest({
  name: "ListCoalitions",
  idKey: "id",
  keyPaths: COALITION_PATHS,
  extractRows: items,
});
registerRequest({
  name: "ListPartyRegistrations",
  idKey: "id",
  keyPaths: REGISTRATION_PATHS,
  extractRows: items,
});
registerRequest({
  name: "ListVoters",
  idKey: "id",
  keyPaths: VOTER_PATHS,
  extractRows: (body) => body?.voters || [],
});
registerRequest({
  name: "ListHardwareKeys",
  idKey: "key_id",
  keyPaths: KEY_PATHS,
  extractRows: (body) => body?.keys || [],
});
registerRequest({
  name: "ListPendingProposals",
  idKey: "id",
  keyPaths: PENDING_PATHS,
  extractRows: (body) => body?.proposals || [],
});
registerRequest({
  name: "ListPrinters",
  idKey: "id",
  keyPaths: PRINTER_PATHS,
  extractRows: (body) => body?.printers || [],
});
registerRequest({
  name: "BallotReviewQueue",
  idKey: "printed_code",
  keyPaths: ["printed_code", "oriented_png_sha256"],
  extractRows: (body) => body?.sheets || [],
});
registerRequest({
  name: "CounterDisagreement",
  idKey: "image_set_id",
  keyPaths: ["image_set_id", "summary"],
  extractRows: (body) => body?.rows || (body?.image_set_id ? [body] : []),
});
registerRequest({
  name: "WriteInCureQueue",
  idKey: "crop_id",
  keyPaths: ["crop_id", "ballot_id", "status", "choice"],
  extractRows: (body) => body?.crops || [],
});
registerRequest({
  name: "UncountableSheets",
  idKey: "printed_code",
  keyPaths: ["printed_code", "pair_id", "reason"],
  extractRows: (body) => body?.sheets || [],
});
registerRequest({
  name: "MailEnvelopeQueue",
  idKey: "printed_code",
  keyPaths: ["printed_code", "person_id", "status"],
  extractRows: (body) => body?.envelopes || [],
});
registerRequest({
  name: "ListCaptures",
  idKey: "png_sha256",
  keyPaths: CAPTURE_PATHS,
  extractRows: (body) => body?.captures || [],
});
registerRequest({
  name: "ListPublishedBallotDefinitions",
  idKey: "id",
  keyPaths: PUBLISHED_PATHS,
  extractRows: (body) => body?.definitions || [],
});
registerRequest({
  name: "ElectionEventLog",
  idKey: "id",
  keyPaths: EVENT_PATHS,
  extractRows: (body) => body?.events || [],
});
