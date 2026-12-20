import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { precinctRowsFromQueryData, precinctsFromList } from "./precinctUnits.js";

describe("precinct units", () => {
  it("keeps precincts and drops county and city", () => {
    const rows = precinctsFromList({
      items: [
        { id: "c", Type: "county", name: "Lane", valid: true },
        { id: "p", Type: "precinct", name: "Ward 5", valid: true },
        { id: "x", Type: "precinct", name: "gone", valid: false },
      ],
    });
    assert.deepEqual(
      rows.map((r) => r.id),
      ["p"],
    );
  });

  it("reads QueryGate ListReportingUnits data", () => {
    const rows = precinctRowsFromQueryData({
      ListReportingUnits: {
        items: [{ id: "p", Type: "Precinct", valid: true }],
      },
    });
    assert.equal(rows[0].id, "p");
  });
});
