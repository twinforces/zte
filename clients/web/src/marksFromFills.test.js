import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { marksFromFills } from "./marksFromFills.js";

describe("marksFromFills", () => {
  it("flips a light tick when the knob rises", () => {
    const fills = { ada: 0.12, dan: 0.01 };
    assert.equal(marksFromFills(fills, 0.1).ada, "mark");
    assert.equal(marksFromFills(fills, 0.4).ada, "no_mark");
    assert.equal(marksFromFills(fills, 0.4).dan, "no_mark");
  });
});
