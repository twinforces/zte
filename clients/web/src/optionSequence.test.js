import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  nextUnusedSequence,
  parseSequence,
  sequenceKey,
  sequencePool,
} from "./optionSequence.js";

describe("optionSequence", () => {
  it("parses comma-separated glyphs", () => {
    assert.deepEqual(parseSequence("🦊, 💀"), ["🦊", "💀"]);
    assert.deepEqual(parseSequence(""), []);
  });

  it("skips sequences already queued", () => {
    const first = nextUnusedSequence([]);
    const second = nextUnusedSequence([sequenceKey(first)]);
    assert.notEqual(sequenceKey(second), sequenceKey(first));
    assert.equal(first.length, 2);
  });

  it("has unique two-glyph pairs", () => {
    const keys = sequencePool(2).map(sequenceKey);
    assert.equal(new Set(keys).size, keys.length);
    assert.ok(keys.length >= 16);
  });
});
