import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { normalizeTypedName, suggestTypedNames } from "./writeInNames.js";

describe("write-in name hints", () => {
  it("collapses case and spaces", () => {
    assert.equal(normalizeTypedName("  Pat   Lee "), "pat lee");
  });

  it("suggests previously typed names by prefix", () => {
    const catalog = ["Pat Lee", "Pat Smith", "Ada Lovelace"];
    assert.deepEqual(suggestTypedNames("pat", catalog), ["Pat Lee", "Pat Smith"]);
    assert.deepEqual(suggestTypedNames("", catalog).slice(0, 2), ["Pat Lee", "Pat Smith"]);
  });
});
