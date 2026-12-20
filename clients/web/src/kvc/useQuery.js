import { useEffect, useState } from "react";
import { getQuery } from "../officialApi.js";
import { cacheKey, getCache } from "./dataCache.js";

/**
 * DataFetcherReactWrapper: if this is the first UI that needs the list,
 * it requests (spinny until complete). Later widgets share the TTL cache.
 */
export function useQuery(name, params, actor, { ttlMs = 30_000 } = {}) {
  const cache = getCache();
  const key = cacheKey(name, params || {}, actor || "");
  const [tick, setTick] = useState(0);
  const [state, setState] = useState(() => {
    const hit = cache.get(key);
    if (hit !== undefined && !cache.stale(key, ttlMs)) {
      return { loading: false, data: hit, error: null };
    }
    return { loading: true, data: hit ?? null, error: null };
  });

  useEffect(() => {
    if (!actor) {
      setState({ loading: false, data: null, error: null });
      return undefined;
    }
    const hit = tick === 0 ? cache.get(key) : undefined;
    if (hit !== undefined && !cache.stale(key, ttlMs)) {
      setState({ loading: false, data: hit, error: null });
      return undefined;
    }
    let cancelled = false;
    setState((s) => ({ ...s, loading: true, error: null }));
    getQuery(name, params || {}, actor).then(
      (data) => {
        cache.put(key, data);
        if (!cancelled) setState({ loading: false, data, error: null });
      },
      (err) => {
        if (!cancelled) {
          setState({
            loading: false,
            data: null,
            error: err,
          });
        }
      },
    );
    return () => {
      cancelled = true;
    };
  }, [key, actor, name, ttlMs, tick, JSON.stringify(params || {})]);

  return {
    ...state,
    refetch() {
      cache.invalidate(name);
      setTick((n) => n + 1);
    },
  };
}

/** Several queries, one TTL cache. First widget to need precincts fetches; Design reuses. */
export function useQueries(requests, actor, { ttlMs = 30_000 } = {}) {
  const cache = getCache();
  const keys = (requests || []).map((r) =>
    cacheKey(r.name, r.params || {}, actor || ""),
  );
  const sig = keys.join(";");
  const [tick, setTick] = useState(0);
  const [state, setState] = useState(() => {
    const data = {};
    let loading = false;
    for (let i = 0; i < (requests || []).length; i++) {
      const hit = cache.get(keys[i]);
      if (hit !== undefined && !cache.stale(keys[i], ttlMs)) {
        data[requests[i].name] = hit;
      } else {
        loading = true;
      }
    }
    return { loading, error: null, data };
  });

  useEffect(() => {
    if (!actor) {
      setState({ loading: false, error: null, data: {} });
      return undefined;
    }
    let cancelled = false;
    const data = {};
    const missing = [];
    (requests || []).forEach((r, i) => {
      const hit = cache.get(keys[i]);
      if (hit !== undefined && !cache.stale(keys[i], ttlMs) && tick === 0) {
        data[r.name] = hit;
      } else {
        missing.push({ r, k: keys[i] });
      }
    });
    if (!missing.length) {
      setState({ loading: false, error: null, data });
      return undefined;
    }
    setState((s) => ({ ...s, loading: true, data: { ...s.data, ...data } }));
    Promise.all(
      missing.map(({ r, k }) =>
        getQuery(r.name, r.params || {}, actor).then((body) => {
          cache.put(k, body);
          return [r.name, body];
        }),
      ),
    ).then(
      (pairs) => {
        if (cancelled) return;
        const next = { ...data };
        for (const [n, body] of pairs) next[n] = body;
        setState({ loading: false, error: null, data: next });
      },
      (err) => {
        if (!cancelled) setState({ loading: false, error: err, data });
      },
    );
    return () => {
      cancelled = true;
    };
  }, [sig, actor, ttlMs, tick]);

  return {
    ...state,
    refetch() {
      for (const r of requests || []) cache.invalidate(r.name);
      setTick((n) => n + 1);
    },
  };
}
