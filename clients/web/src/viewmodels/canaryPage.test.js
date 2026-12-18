import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { CANARY_GREETING, screenFromCanaryPage } from "./canaryPage.js";

describe("screenFromCanaryPage", () => {
  it("greets a Patriot and lists occupancy", () => {
    const s = screenFromCanaryPage({
      "@type": "ZTE.CanaryPage",
      revealed_at: "2026-11-03T21:00:00Z",
      image_asset: "CanaryBallot",
      recorded: [
        { contest: "Mayor", option: "Ada Lovelace", state: "mark" },
        { contest: "Mayor", option: "Dan Sullivan", state: "no_mark" },
      ],
    });
    assert.equal(s.greeting, CANARY_GREETING);
    assert.equal(s.image_asset, "CanaryBallot");
    assert.equal(s.contests[0].options[0].marked, true);
  });

  it("refuses a civil name", () => {
    const s = screenFromCanaryPage({
      "@type": "ZTE.CanaryPage",
      given_name: "Ada",
      recorded: [{ contest: "Mayor", option: "Ada Lovelace", state: "mark" }],
    });
    assert.equal(s.error, "pii_leak");
  });
});
