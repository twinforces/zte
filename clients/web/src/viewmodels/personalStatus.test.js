import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { screenFromPersonalStatus } from "./personalStatus.js";

describe("screenFromPersonalStatus", () => {
  it("participation", () => {
    const s = screenFromPersonalStatus({
      "@type": "ZTE.PersonalViewAck",
      kind: "participation",
      at: "2026-12-15T20:00:00Z",
      note: "registered",
    });
    assert.equal(s.headline, "You voted. We got it.");
  });

  it("rejects leaked family_name", () => {
    const s = screenFromPersonalStatus({
      "@type": "ZTE.PersonalViewAck",
      kind: "participation",
      family_name: "Lovelace",
    });
    assert.equal(s.error, "pii_leak");
    assert.equal(s.field, "family_name");
  });
});
