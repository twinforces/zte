import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { PHASE_IDS, listsFromQuery } from "./phaseChecklists.js";

describe("phase checklists viewmodel", () => {
  it("refuses a missing type and a missing phase", () => {
    assert.equal(listsFromQuery(null).error, "not_phase_checklists");
    assert.equal(listsFromQuery({ "@type": "ZTE.CardInventory" }).error, "not_phase_checklists");
    const phases = PHASE_IDS.filter((id) => id !== "retain_remove").map((id) => ({
      id,
      items: [],
    }));
    assert.equal(
      listsFromQuery({ "@type": "ZTE.PhaseChecklists", phases }).error,
      "missing_phase",
    );
  });

  it("keeps overlay and remaining counts", () => {
    const body = {
      "@type": "ZTE.PhaseChecklists",
      overlay_id: "nh",
      label: "New Hampshire",
      remaining_count: 2,
      checked_count: 1,
      item_count: 3,
      note: "A checked box is a named claim. It is not proof.",
      phases: PHASE_IDS.map((id) => ({ id, items: [] })),
    };
    const view = listsFromQuery(body);
    assert.equal(view.error, undefined);
    assert.equal(view.overlay_id, "nh");
    assert.equal(view.remaining_count, 2);
    assert.match(view.note, /not proof/i);
  });
});
