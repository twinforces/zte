import { useQueries } from "./useQuery.js";

/**
 * DataFetcherReactWrapper: wrap the widgets that need lists.
 * First mount fetches (spinny); later mounts reuse the TTL cache.
 */
export default function QueryGate({
  requests,
  actor,
  children,
  fallback = <p className="text-sm text-slate-500">Loading…</p>,
}) {
  const q = useQueries(requests, actor);
  if (q.loading && Object.keys(q.data || {}).length === 0) return fallback;
  if (typeof children === "function") return children(q);
  return children;
}