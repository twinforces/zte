import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { webcrypto } from "node:crypto";
import {
  dontKnowFirmwareLabel,
  factsFromWalk,
  hardwareFromInventory,
  sha256Hex,
} from "./hardwareInventory.js";

if (!globalThis.crypto) {
  globalThis.crypto = webcrypto;
}

describe("hardware walk facts", () => {
  it("omits blank firmware so the report can say Don't Know", () => {
    const facts = factsFromWalk(
      {
        product: "EPSON ET-2750 Series",
        manufacturer: "Epson",
        serial: "X4DQ065597",
        firmware: "  ",
      },
      "aa".repeat(32),
    );
    assert.equal(facts.product, "EPSON ET-2750 Series");
    assert.equal(facts.firmware, undefined);
    assert.equal(facts.png_sha256.length, 64);
    assert.equal(dontKnowFirmwareLabel(), "Don't Know");
  });

  it("hashes the photo bytes, not OCR text", async () => {
    const hex = await sha256Hex(new TextEncoder().encode("about-box"));
    assert.equal(hex.length, 64);
  });
});

describe("hardwareFromInventory", () => {
  it("paints the public CM-8 rows", () => {
    const shown = hardwareFromInventory({
      "@type": "ZTE.HardwareInventory",
      standard: "VVSG 2.0 14.3-C / 3.2-E; NIST SP 800-53 CM-8 CM-2 CM-3; SP 800-128",
      item_count: 1,
      items: [{ device_id: "epson-47", serial: "X4DQ065597", dont_know_firmware: true }],
    });
    assert.equal(shown.item_count, 1);
    assert.match(shown.standard, /CM-8/);
    assert.equal(shown.items[0].dont_know_firmware, true);
  });

  it("rejects a non-inventory body", () => {
    assert.equal(hardwareFromInventory({ "@type": "nope" }).error, "not_hardware_inventory");
  });
});
