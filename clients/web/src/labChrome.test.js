import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { labChrome, labSuffix } from "./labChrome.js";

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

describe("labSuffix", () => {
  it("keeps lab=1 on clerk links", () => {
    assert.equal(labSuffix("?lab=1"), "?lab=1");
    assert.equal(labSuffix(""), "");
  });
});
