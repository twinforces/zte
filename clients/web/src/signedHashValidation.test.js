import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { DONT_KNOW_BINARY, binaryLabel, panelFromSignedHash } from "./signedHashValidation.js";

const SHA = "ab".repeat(32);

describe("panelFromSignedHash", () => {
  it("refuses a missing type", () => {
    assert.equal(panelFromSignedHash(null).error, "not_signed_hash");
    assert.equal(
      panelFromSignedHash({ "@type": "ZTE.SystemIdentification" }).error,
      "not_signed_hash",
    );
  });

  it("keeps hex and Don't Know binaries", () => {
    const view = panelFromSignedHash({
      "@type": "ZTE.SignedHashValidation",
      standard: "VVSG 2.0 TA3.2-E",
      report_sha256: SHA,
      dont_know_binaries: ["zte-counter-cpp"],
      note: "Empty binary is Don't Know.",
    });
    assert.equal(view.error, undefined);
    assert.equal(view.report_sha256, SHA);
    assert.equal(view.dont_know_binaries[0], "zte-counter-cpp");
    assert.equal(binaryLabel(null), DONT_KNOW_BINARY);
    assert.equal(binaryLabel(SHA), SHA);
  });
});
