import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  DEMO_ALERT,
  DEMO_ENVIRONMENT_HEADER,
  demoDecision,
  handleDemoRequest,
  queryNameFromPath,
} from "./staticDemo.js";

describe("demo chrome", () => {
  it("names the hosted toy without a crypto ledger", () => {
    assert.equal(
      DEMO_ENVIRONMENT_HEADER,
      "DEMO ENVIRONMENT ONLY (NO CRYPTO LEDGER)",
    );
  });
});

describe("demoDecision", () => {
  it("treats commands as writes", () => {
    assert.equal(demoDecision({ method: "POST", pathname: "/commands/RegisterVoter" }).kind, "write");
    assert.equal(demoDecision({ method: "PUT", pathname: "/queries/x" }).kind, "write");
  });

  it("treats queries and preview as reads", () => {
    assert.equal(demoDecision({ method: "GET", pathname: "/queries/PublicAggregates" }).kind, "query");
    assert.equal(demoDecision({ method: "GET", pathname: "/preview/ballot.png" }).kind, "media");
    assert.equal(demoDecision({ method: "GET", pathname: "/export/ballot-definition.yaml" }).kind, "export");
    assert.equal(demoDecision({ method: "GET", pathname: "/export/ballot-definition.json" }).kind, "export");
  });
});

describe("queryNameFromPath", () => {
  it("reads the query name under /zte/app too", () => {
    assert.equal(queryNameFromPath("/queries/CardInventory"), "CardInventory");
    assert.equal(queryNameFromPath("/zte/app/queries/CardInventory"), "CardInventory");
  });
});

describe("handleDemoRequest", () => {
  it("alerts and 403s writes with the exact demo sentence", async () => {
    const alerts = [];
    const r = await handleDemoRequest("/commands/IssueBallotSheet", { method: "POST" }, {
      origFetch: async () => {
        throw new Error("must not hit network");
      },
      alertFn: (msg) => alerts.push(msg),
    });
    assert.equal(r.status, 403);
    const data = await r.json();
    assert.equal(data.message, DEMO_ALERT);
    assert.equal(data.message, "(this is just a demo)");
    assert.deepEqual(alerts, ["(this is just a demo)"]);
  });

  it("returns canned public aggregates", async () => {
    const r = await handleDemoRequest("/queries/PublicAggregates", { method: "GET" }, {
      origFetch: async () => {
        throw new Error("must not hit network");
      },
      alertFn: () => {
        throw new Error("must not alert on GET");
      },
    });
    assert.equal(r.status, 200);
    const data = await r.json();
    assert.equal(data.body.active_count, 1168);
    assert.equal(data.body["@type"], "ZTE.PublicAggregates");
  });

  it("returns a canned JSON shop package", async () => {
    const r = await handleDemoRequest("/export/ballot-definition.json", { method: "GET" }, {
      origFetch: async () => {
        throw new Error("must not hit network");
      },
      alertFn: () => {
        throw new Error("must not alert on GET");
      },
    });
    assert.equal(r.status, 200);
    const data = await r.json();
    assert.equal(data["@type"], "ZTE.BallotDefinitionShopPackage");
  });
});
