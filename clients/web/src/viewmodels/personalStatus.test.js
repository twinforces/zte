import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { screenFromPersonalStatus, softwareFromIdentification } from "./personalStatus.js";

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

describe("softwareFromIdentification", () => {
  it("lists counter hashes for the public board", () => {
    const s = softwareFromIdentification({
      "@type": "ZTE.SystemIdentification",
      product_name: "Zero-Trust Election",
      runtime: "python",
      ledger: "duckdb",
      fabric_version: null,
      counters: [
        {
          name: "zte-counter-cpp",
          language: "C++",
          source_sha256: "ab".repeat(32),
          binary_sha256: null,
        },
      ],
      style_hashes: [],
    });
    assert.equal(s.product, "Zero-Trust Election");
    assert.equal(s.counters[0].name, "zte-counter-cpp");
    assert.equal(s.counters[0].source_sha256.length, 64);
  });

  it("rejects a non-identification body", () => {
    assert.equal(softwareFromIdentification({ "@type": "nope" }).error, "not_identification");
  });
});
