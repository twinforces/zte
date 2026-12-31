/** Hub tiles follow the command matrix. A refuse cell is not a desk. */

export const DESKS = [
  { id: "hub", href: "/official", label: "Desks" },
  {
    id: "register",
    href: "/official/register",
    label: "Register",
    command: "RegisterVoter",
    blurb: "Voter Records Interchange: name, address, ids, classifications, freeze, precinct mirror. Correction is a new line.",
  },
  {
    id: "create",
    href: "/official/create",
    label: "Create",
    command: "DefineContest",
    blurb: "Election Results Reporting contests: vote variation, votes allowed, district, options. Government seat.",
  },
  {
    id: "ballotdesign",
    href: "/official/ballotdesign",
    label: "Design",
    command: "PublishBallotDefinition",
    blurb: "Ballot Definition format (edges, orientation, OMR), face, publish, issue signed sheets.",
  },
  {
    id: "clerks",
    href: "/official/clerks",
    label: "Clerks",
    command: "EnrollHardwareKey",
    blurb: "Named vouch: who said this key exists, which commands it may issue. Revoke the card. No passwords.",
  },
  {
    id: "cure",
    href: "/official/cure",
    label: "Cure",
    officialdom: true,
    blurb: "Envelope signature review. Obvious match is one official. Mismatch is two parties. Then the 21-day cure.",
  },
  {
    id: "inventory",
    href: "/official/inventory",
    label: "Inventory",
    officialdom: true,
    blurb: "Tote and ScanStation sheet counts, unique U, two-party occupancy log. No scanner contest totals.",
  },
  {
    id: "marks",
    href: "/official/marks",
    label: "Marks",
    officialdom: true,
    blurb: "Two-party station for overvote, undervote, unreadable, and non-vote. Close-contest gallery and L&A hashes.",
  },
  {
    id: "proofing",
    href: "/official/proofing",
    label: "Proofing",
    command: "PublishBallotDefinition",
    blurb: "Ten named Ballot Definition checks. Not ninety vendor reports.",
  },
  {
    id: "schema",
    href: "/official/schema",
    label: "Catalog",
    command: "DefineContest",
    blurb: "Search, inspect, and edit every schema object from the same key list.",
  },
  {
    id: "config",
    href: "/official/config",
    label: "Config",
    command: "SignConfigChange",
    blurb: "Probe host facts. Drift waits for Accept this config or Refuse this config. Not auto-heal.",
  },
  {
    id: "hardware",
    href: "/official/hardware",
    label: "Hardware",
    command: "RecordObservedConfig",
    blurb: "Walk each machine. Type CM-8 fields. Photograph the glass. Public VVSG 14.3-C report. Not tote inventory.",
  },
  {
    id: "checklists",
    href: "/official/checklists",
    label: "Checklists",
    command: "CheckPhaseItem",
    blurb: "Pre-election, L&A, poll worker, election night, retain and remove. County overlay is data. A tick is not proof.",
  },
];

export function roleFromKey(body) {
  if (!body || body["@type"] !== "ZTE.HardwareKey") {
    return { error: "not_hardware_key" };
  }
  return { role: body.role || "official" };
}

export function deskVisible(desk, matrix, role) {
  if (!desk || desk.id === "hub") return true;
  const key = String(role || "official");
  if (!matrix?.cells && !matrix?.officialdom) return true;
  if (desk.officialdom) {
    const office = matrix?.officialdom || [];
    return office.includes(key);
  }
  if (!desk.command) return true;
  const cell = matrix?.cells?.[desk.command]?.[key];
  if (cell == null) return true;
  return cell !== "refuse";
}

export function visibleDesks(matrix, role) {
  return DESKS.filter((d) => deskVisible(d, matrix, role));
}
