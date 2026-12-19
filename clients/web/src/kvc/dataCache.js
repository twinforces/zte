/** Shared TTL cache. First widget to need a list fetches; others reuse. */

const store = new Map();

export function cacheKey(name, params = {}, actor = "") {
  const keys = Object.keys(params)
    .sort()
    .map((k) => `${k}=${params[k] ?? ""}`);
  return `${actor}|${name}|${keys.join("&")}`;
}

export function getCache() {
  return {
    get(key) {
      const hit = store.get(key);
      return hit ? hit.value : undefined;
    },
    age(key) {
      const hit = store.get(key);
      return hit ? Date.now() - hit.at : Infinity;
    },
    stale(key, ttlMs) {
      return this.age(key) > ttlMs;
    },
    put(key, value) {
      store.set(key, { value, at: Date.now() });
    },
    invalidate(name) {
      for (const k of [...store.keys()]) {
        if (k.includes(`|${name}|`)) store.delete(k);
      }
    },
    clear() {
      store.clear();
    },
  };
}
