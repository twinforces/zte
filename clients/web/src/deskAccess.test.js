import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { deskVisible, roleFromKey, visibleDesks } from "./deskAccess.js";

const matrix = {
  officialdom: ["official", "registrar", "auditor"],
  cells: {
    RegisterVoter: { official: "pending", party: "refuse", observer: "refuse" },
    DefineContest: { official: "gov", party: "refuse", observer: "refuse" },
    EnrollHardwareKey: { official: "live", party: "live", observer: "refuse" },
    CheckPhaseItem: { official: "live", party: "refuse", observer: "refuse" },
    PublishBallotDefinition: { official: "gov", party: "refuse", observer: "refuse" },
    SignConfigChange: { official: "live", party: "refuse", observer: "refuse" },
    RecordObservedConfig: { official: "live", party: "refuse", observer: "refuse" },
  },
};

describe("deskVisible", () => {
  it("hides register from a party key and keeps clerks", () => {
    const party = visibleDesks(matrix, "party").map((d) => d.id);
    assert.equal(party.includes("register"), false);
    assert.equal(party.includes("create"), false);
    assert.equal(party.includes("clerks"), true);
    assert.equal(party.includes("inventory"), false);
  });

  it("keeps officialdom desks for an official", () => {
    const ids = visibleDesks(matrix, "official").map((d) => d.id);
    assert.equal(ids.includes("register"), true);
    assert.equal(ids.includes("inventory"), true);
    assert.equal(deskVisible({ id: "hub" }, matrix, "observer"), true);
  });

  it("reads role from HardwareKey", () => {
    assert.equal(roleFromKey({ "@type": "ZTE.HardwareKey", role: "party" }).role, "party");
    assert.equal(roleFromKey({ "@type": "nope" }).error, "not_hardware_key");
  });
});
