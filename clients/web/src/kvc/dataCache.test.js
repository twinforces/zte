import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { cacheKey, getCache } from "./dataCache.js";

describe("dataCache", () => {
  it("shares a TTL entry across widgets", () => {
    const cache = getCache();
    cache.clear();
    const key = cacheKey("ListParties", {}, "gov");
    cache.put(key, { parties: [{ abbreviation: "DEM" }] });
    assert.equal(cache.get(key).parties[0].abbreviation, "DEM");
    assert.equal(cache.stale(key, 30_000), false);
    cache.invalidate("ListParties");
    assert.equal(cache.get(key), undefined);
  });
});
