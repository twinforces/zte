/** Five election-phase checklists. County overlay is data. A tick is not proof. */

export const PHASE_IDS = [
  "pre_election",
  "logic_and_accuracy",
  "poll_worker",
  "election_night",
  "retain_remove",
];

export function listsFromQuery(body) {
  if (!body || body["@type"] !== "ZTE.PhaseChecklists") {
    return { error: "not_phase_checklists" };
  }
  const phases = Array.isArray(body.phases) ? body.phases : [];
  const ids = phases.map((p) => p.id);
  if (PHASE_IDS.some((id) => !ids.includes(id))) {
    return { error: "missing_phase" };
  }
  return {
    overlay_id: body.overlay_id || "product",
    label: body.label || "",
    precinct_id: body.precinct_id || "*",
    item_count: body.item_count || 0,
    remaining_count: body.remaining_count || 0,
    checked_count: body.checked_count || 0,
    note: body.note || "",
    phases,
  };
}
