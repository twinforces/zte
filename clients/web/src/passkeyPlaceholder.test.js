import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { PASSKEY_DISCLAIMERS, b64urlToBuf, bufToB64url } from "./passkeyPlaceholder.js";

describe("passkey PLACEHOLDER helpers", () => {
  it("every disclaimer names PLACEHOLDER", () => {
    assert.ok(PASSKEY_DISCLAIMERS.length >= 6);
    for (const line of PASSKEY_DISCLAIMERS) {
      assert.match(line, /PLACEHOLDER/);
    }
  });

  it("round-trips challenge bytes as base64url", () => {
    const raw = new Uint8Array([1, 2, 3, 250, 255]).buffer;
    const encoded = bufToB64url(raw);
    assert.equal(encoded.includes("="), false);
    assert.deepEqual(new Uint8Array(b64urlToBuf(encoded)), new Uint8Array(raw));
  });
});
