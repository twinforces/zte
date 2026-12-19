import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { patchKeyPath, setValueForKeyPath, valueForKeyPath } from "./keyPath.js";

describe("keyPath", () => {
  it("reads nested paths and array @index", () => {
    const model = { party: { abbreviation: "DEM" }, options: [{ name: "Ada" }] };
    assert.equal(valueForKeyPath(model, "party.abbreviation"), "DEM");
    assert.equal(valueForKeyPath(model, "options.@0.name"), "Ada");
    assert.equal(valueForKeyPath(model, "missing.x"), null);
  });

  it("late-binds writes without extra handlers", () => {
    const model = { name: "Mayor" };
    setValueForKeyPath(model, "kind", "candidate_office");
    setValueForKeyPath(model, "layout.group", "Federal");
    assert.equal(model.kind, "candidate_office");
    assert.equal(model.layout.group, "Federal");
    const next = patchKeyPath(model, "name", "Sheriff");
    assert.equal(next.name, "Sheriff");
    assert.equal(model.name, "Mayor");
  });
});
