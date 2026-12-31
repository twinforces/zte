import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { officialDesk } from "./officialPath.js";

describe("officialDesk", () => {
  it("maps nested clerk paths", () => {
    assert.equal(officialDesk("/official"), "hub");
    assert.equal(officialDesk("/official/"), "hub");
    assert.equal(officialDesk("/official/register"), "register");
    assert.equal(officialDesk("/official/create"), "create");
    assert.equal(officialDesk("/official/ballotdesign"), "ballotdesign");
    assert.equal(officialDesk("/official/clerks"), "clerks");
    assert.equal(officialDesk("/official/cure"), "cure");
    assert.equal(officialDesk("/official/inventory"), "inventory");
    assert.equal(officialDesk("/official/marks"), "marks");
    assert.equal(officialDesk("/official/proofing"), "proofing");
    assert.equal(officialDesk("/official/schema"), "schema");
    assert.equal(officialDesk("/official/config"), "config");
    assert.equal(officialDesk("/official/hardware"), "hardware");
    assert.equal(officialDesk("/official/checklists"), "checklists");
    assert.equal(officialDesk("/zte/app/official"), "hub");
    assert.equal(officialDesk("/zte/app/official/marks"), "marks");
  });

  it("ignores the public board", () => {
    assert.equal(officialDesk("/"), null);
    assert.equal(officialDesk("/docs"), null);
  });
});
