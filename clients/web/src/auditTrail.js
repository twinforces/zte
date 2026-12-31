/** Official who / what / why. Who and what are the desk; why is clerk copy. */

export const WHY_STORAGE = "zte.audit.why";
export const WHY_EDITED_STORAGE = "zte.audit.whyEdited";

const SLOT = Symbol.for("zte.auditTrail");

export const DESK_WHAT = {
  hub: "Official work",
  register: "Updating voter info",
  create: "Creating ballot",
  ballotdesign: "Creating ballot",
  clerks: "Enrolling clerk card",
  cure: "Reviewing mail envelope",
  inventory: "Recording box inventory",
  marks: "Recording ballot interpretation",
  proofing: "Proofing ballot definition",
  schema: "Updating catalog",
  config: "Signing config change",
  hardware: "Recording hardware inventory",
  checklists: "Recording phase checklist",
};

export const SCHEMA_WHAT = {
  Party: "Updating party catalog",
  Contest: "Updating contest",
  Option: "Updating option",
  ReportingUnit: "Updating reporting unit",
  Office: "Updating office",
  ElectionAdministration: "Updating election administration",
  PollingLocation: "Updating polling location",
  Header: "Updating header",
  Coalition: "Updating coalition",
  PartyRegistration: "Recording party registration",
  BallotDesign: "Creating ballot",
  Voter: "Updating voter info",
  HardwareKey: "Enrolling clerk card",
  PendingProposal: "Endorsing pending command",
  Printer: "Printing ballots",
  Capture: "Recording capture",
  PublishedBallot: "Publishing ballot definition",
  ElectionEvent: "Recording election event",
};

export function defaultWhat(desk, schemaName) {
  if (desk === "schema" && schemaName) {
    return SCHEMA_WHAT[schemaName] || `Updating ${schemaName}`;
  }
  return DESK_WHAT[desk] || "Official work";
}

export function defaultWhy(what) {
  return `${what || "Official work"} for testing`;
}

export function resolveWhy(what, storedWhy, edited) {
  const stored = storedWhy == null ? "" : String(storedWhy);
  if (edited && stored.trim() !== "") return stored;
  return defaultWhy(what);
}

export function whyIsCustom(why, what) {
  const text = why == null ? "" : String(why).trim();
  if (!text) return false;
  const action = String(what || "").trim();
  return text !== action && text !== defaultWhy(action);
}

export function readStoredWhy(storage) {
  if (!storage) return { why: "", edited: false };
  try {
    return {
      why: storage.getItem(WHY_STORAGE) || "",
      edited: storage.getItem(WHY_EDITED_STORAGE) === "1",
    };
  } catch {
    return { why: "", edited: false };
  }
}

export function writeStoredWhy(storage, why, edited) {
  if (!storage) return;
  try {
    if (edited) {
      storage.setItem(WHY_STORAGE, why);
      storage.setItem(WHY_EDITED_STORAGE, "1");
    } else {
      storage.removeItem(WHY_STORAGE);
      storage.removeItem(WHY_EDITED_STORAGE);
    }
  } catch {
    /* private mode */
  }
}

export function setAuditSlot(trail) {
  globalThis[SLOT] = trail;
}

export function getAuditSlot() {
  return globalThis[SLOT] || {};
}
