/** Named list GETs for to-one (and to-many) catalog pointers.
 * Register once. Fields store the name. Popups look it up.
 */
import { registerRequest } from "grumpy-react";

export const UNIT_PATHS = [
  "Type",
  {
    key: "name",
    path: "Name.Text.@0.Value",
    title: "name",
    fallback: (u) => u.name || u.Number || u.id,
  },
];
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
export const STYLE_PATHS = ["precinct_id", "party_id"];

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
