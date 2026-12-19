import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { TypeEnum, TypeNumber, TypeString } from "./uiTypes.js";

describe("uiTypes", () => {
  it("treats HTML strings as typed values", () => {
    const n = new TypeNumber({ required: true, min: 1, integer: true });
    assert.equal(n.fromInput("3"), 3);
    assert.equal(n.validate("x"), "not a number");
    assert.equal(n.validate(0), "below minimum");
    assert.equal(n.validate(2), null);
  });

  it("enumerates pick-one values", () => {
    const kind = TypeEnum.fromValues(["candidate_office", "initiative"], {
      required: true,
    });
    assert.equal(kind.widget, "select");
    assert.equal(kind.validate("initiative"), null);
    assert.equal(kind.validate("mayor"), "not in list");
    assert.equal(kind.displayFormat("initiative"), "initiative");
  });

  it("required string is the dumb form layer", () => {
    const t = new TypeString({ required: true });
    assert.equal(t.validate("  "), "required");
    assert.equal(t.validate("DEM"), null);
  });
});
