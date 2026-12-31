import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  defaultWhat,
  defaultWhy,
  resolveWhy,
  whyIsCustom,
  readStoredWhy,
  writeStoredWhy,
} from "./auditTrail.js";

describe("audit trail defaults", () => {
  it("names the desk action", () => {
    assert.equal(defaultWhat("register"), "Updating voter info");
    assert.equal(defaultWhat("create"), "Creating ballot");
    assert.equal(defaultWhat("ballotdesign"), "Creating ballot");
    assert.equal(defaultWhat("clerks"), "Enrolling clerk card");
    assert.equal(defaultWhat("inventory"), "Recording box inventory");
    assert.equal(defaultWhat("marks"), "Recording ballot interpretation");
    assert.equal(defaultWhat("proofing"), "Proofing ballot definition");
    assert.equal(defaultWhat("config"), "Signing config change");
    assert.equal(defaultWhat("hardware"), "Recording hardware inventory");
    assert.equal(defaultWhat("checklists"), "Recording phase checklist");
    assert.equal(defaultWhat("schema", "Voter"), "Updating voter info");
    assert.equal(defaultWhat("schema", "BallotDesign"), "Creating ballot");
    assert.equal(defaultWhat("schema", "ElectionEvent"), "Recording election event");
  });

  it("keeps a clerk why for the session", () => {
    assert.equal(defaultWhy("Creating ballot"), "Creating ballot for testing");
    assert.equal(
      resolveWhy("Creating ballot", "HAVA id batch", true),
      "HAVA id batch",
    );
    assert.equal(
      resolveWhy("Creating ballot", "HAVA id batch", false),
      "Creating ballot for testing",
    );
    assert.equal(
      resolveWhy("Updating voter info", "   ", true),
      "Updating voter info for testing",
    );
  });

  it("treats the form default as not custom", () => {
    assert.equal(whyIsCustom("Creating ballot", "Creating ballot"), false);
    assert.equal(
      whyIsCustom("Creating ballot for testing", "Creating ballot"),
      false,
    );
    assert.equal(whyIsCustom("HAVA id batch", "Creating ballot"), true);
    assert.equal(whyIsCustom("", "Creating ballot"), false);
  });

  it("persists only a custom why", () => {
    const store = new Map();
    const storage = {
      getItem: (k) => (store.has(k) ? store.get(k) : null),
      setItem: (k, v) => store.set(k, String(v)),
      removeItem: (k) => store.delete(k),
    };
    writeStoredWhy(storage, "Creating ballot for testing", false);
    assert.deepEqual(readStoredWhy(storage), { why: "", edited: false });
    writeStoredWhy(storage, "HAVA id batch", true);
    assert.deepEqual(readStoredWhy(storage), { why: "HAVA id batch", edited: true });
  });
});
