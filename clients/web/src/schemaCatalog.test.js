import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { getSchema, listSchemas } from "grumpy-react";
import "./requestRepo.js";
import "./schemaCatalog.js";

describe("schema catalog", () => {
  it("registers a schema for every catalog list", () => {
    const names = listSchemas().map((s) => s.name);
    for (const name of [
      "Party",
      "Contest",
      "Option",
      "ReportingUnit",
      "Office",
      "ElectionAdministration",
      "PollingLocation",
      "Header",
      "Coalition",
      "PartyRegistration",
      "BallotStyle",
    ]) {
      assert.ok(names.includes(name), name);
    }
    assert.equal(getSchema("Party").command, "DefineParty");
    assert.equal(getSchema("BallotStyle").command, undefined);
    assert.equal(getSchema("Option").request, "ListContests");
  });
});
