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
