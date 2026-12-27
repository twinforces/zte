import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { acceptLabel, canSignOff, refuseLabel } from "./configProbe.js";

describe("config probe sign-off", () => {
  it("only offers buttons while disagreed and unsigned", () => {
    assert.equal(canSignOff({ status: "matched" }), false);
    assert.equal(canSignOff({ status: "disagreed" }), true);
    assert.equal(
      canSignOff({ status: "disagreed", sign_off: { decision: "refuse" } }),
      false,
    );
  });

  it("names the two clerk buttons", () => {
    assert.equal(acceptLabel(), "Accept this config");
    assert.equal(refuseLabel(), "Refuse this config");
  });
});
