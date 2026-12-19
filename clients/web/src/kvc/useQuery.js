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
