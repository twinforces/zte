import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { labChrome } from "./labChrome.js";

describe("labChrome", () => {
  it("is off for projected users", () => {
    assert.equal(labChrome(""), false);
    assert.equal(labChrome("?foo=1"), false);
  });

  it("is on only with lab=1", () => {
    assert.equal(labChrome("?lab=1"), true);
    assert.equal(labChrome("?lab=true"), false);
  });
});
