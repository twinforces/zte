import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { columnsFromKeyPaths, pickKeyPaths } from "./tableHelper.js";

describe("tableHelper", () => {
  it("builds typed columns from key paths", () => {
    const cols = columnsFromKeyPaths(["abbreviation", "name"], {
      abbreviation: { label: "abbreviation", type: "string" },
      name: { label: "party name", type: "string" },
    });
    assert.equal(cols[0].key, "abbreviation");
    assert.equal(cols[1].title, "party name");
    assert.equal(cols[1].field.type, "string");
    const nested = columnsFromKeyPaths([
      { key: "name", path: "Name.Text.@0.Value", fallback: (u) => u.id },
    ]);
    assert.equal(nested[0].key, "Name.Text.@0.Value");
    assert.equal(typeof nested[0].fallback, "function");
  });

  it("picks nested paths onto a form model for the pencil", () => {
    const row = {
      Type: "precinct",
      Name: { Text: [{ Value: "Dunes" }] },
    };
    const model = pickKeyPaths(row, [
      "Type",
      { key: "name", path: "Name.Text.@0.Value" },
    ]);
    assert.deepEqual(model, { Type: "precinct", name: "Dunes" });
  });

  it("uses fallback when the nested name path is missing", () => {
    const model = pickKeyPaths(
      { Type: "precinct", id: "p1", Number: "100" },
      [
        {
          key: "name",
          path: "Name.Text.@0.Value",
          fallback: (u) => u.name || u.Number || u.id,
        },
      ],
    );
    assert.equal(model.name, "100");
  });
});
