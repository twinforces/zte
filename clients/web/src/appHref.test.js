import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { appHref, sheetPngHref } from "./appHref.js";

describe("appHref", () => {
  it("keeps live Vite paths at /", () => {
    assert.equal(appHref("/official", { base: "/" }), "/official");
    assert.equal(appHref("/official/marks", { base: "/", search: "?lab=1" }), "/official/marks?lab=1");
    assert.equal(appHref("/", { base: "/" }), "/");
  });

  it("prefixes the Pages walkthrough base", () => {
    assert.equal(appHref("/official/marks", { base: "/zte/app/" }), "/zte/app/official/marks");
    assert.equal(
      appHref("/official/register?lab=1", { base: "/zte/app/" }),
      "/zte/app/official/register?lab=1",
    );
  });
});

describe("sheetPngHref", () => {
  it("points at the canned face under the Pages base", () => {
    assert.equal(sheetPngHref({ base: "/zte/app/" }), "/zte/app/objects/sheet.png");
  });
});
