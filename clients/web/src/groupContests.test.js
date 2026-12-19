import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { groupContests } from "./groupContests.js";

describe("groupContests", () => {
  it("nests closed-primary races by place then party", () => {
    const grouped = groupContests([
      {
        name: "US Senator (Democrat)",
        section: "Federal",
        PrimaryPartyIds: ["DEM"],
      },
      {
        name: "US Senator (Republican)",
        section: "Federal",
        PrimaryPartyIds: ["REP"],
      },
      { name: "Sheriff", group: "Lane" },
      {
        name: "Precinct Committee Person 703 (Democrat)",
        group: "703",
        PrimaryPartyIds: ["DEM"],
      },
    ]);
    assert.equal(grouped[0].location, "Federal offices");
    assert.deepEqual(
      grouped[0].parties.map((p) => p.party),
      ["DEM", "REP"],
    );
    const pcp = grouped.find((g) => g.location === "Precinct committee person");
    assert.ok(pcp);
    assert.equal(pcp.parties[0].contests[0].group, "703");
    const lane = grouped.find((g) => g.location === "Lane");
    assert.equal(lane.parties.length, 1);
    assert.equal(lane.parties[0].party, "all");
  });

  it("does not invent a party nest on the November general", () => {
    const grouped = groupContests([
      { name: "US Senator", group: "Federal" },
      { name: "Measure 20-388", group: "City of Eugene" },
    ]);
    assert.equal(grouped.every((g) => g.parties.length === 1), true);
    assert.equal(grouped.every((g) => g.parties[0].party === "all"), true);
  });
});
