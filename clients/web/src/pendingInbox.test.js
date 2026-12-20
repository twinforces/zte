import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { seatAlreadySigned } from "./pendingInbox.js";

describe("seatAlreadySigned", () => {
  it("hides endorse after this seat already signed", () => {
    const p = { signed_seat_ids: ["gov", "party-a"] };
    assert.equal(seatAlreadySigned(p, "party-a"), true);
    assert.equal(seatAlreadySigned(p, "party-b"), false);
  });

  it("treats missing seats as unsigned", () => {
    assert.equal(seatAlreadySigned({}, "gov"), false);
    assert.equal(seatAlreadySigned(null, "gov"), false);
  });
});
