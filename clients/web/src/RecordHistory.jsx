import { useEffect, useState } from "react";
import { labChrome } from "./labChrome.js";
import { useQuery } from "grumpy-react";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";

export default function RecordHistory({ actor, recordId = "", note }) {
  const [id, setId] = useState(recordId);
  const historyQ = useQuery("RecordHistory", { id }, actor, {
    enabled: Boolean(id && actor),
  });
  const lines = historyQ.data?.lines || [];
  const err = historyQ.error ? String(historyQ.error.message || historyQ.error) : "";

  useEffect(() => {
    setId(recordId);
  }, [recordId]);

  function onSubmit(ev) {
    ev.preventDefault();
    if (!id) return;
    historyQ.refetch();
  }

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
      <h2 className="text-lg font-medium">Record history</h2>
      <p className="text-sm text-slate-400">
        Who (card), what (fact type), when (UTC), why (session copy or command
        reason), from (server-seen IP), browser (User-Agent). Facts that mention
        this id. Not an overwrite of one Fabric key. Queries do not write.
      </p>
      <form onSubmit={onSubmit} className="flex flex-wrap gap-2">
        <input
          className={inp}
          placeholder="record id"
          value={id}
          onChange={(e) => setId(e.target.value)}
        />
        <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
          Inspect
        </button>
      </form>
      {err ? <p className="text-sm text-amber-400">{err}</p> : null}
      {lines.length === 0 && id ? (
        <p className="text-sm text-slate-500">No facts mention this id yet.</p>
      ) : null}
      {lines.length > 0 ? (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-200">
            <thead className="text-slate-400">
              <tr>
                <th className="py-1 pr-3">When</th>
                <th className="py-1 pr-3">Who</th>
                <th className="py-1 pr-3">What</th>
                <th className="py-1 pr-3">Why</th>
                <th className="py-1 pr-3">From</th>
                <th className="py-1">Browser</th>
              </tr>
            </thead>
            <tbody>
              {lines.map((line) => (
                <tr key={line.fact_id} className="border-t border-slate-800 align-top">
                  <td className="py-2 pr-3 font-mono text-xs">{line.when || "—"}</td>
                  <td className="py-2 pr-3">{line.who || "—"}</td>
                  <td className="py-2 pr-3">{line.what || "—"}</td>
                  <td className="py-2 pr-3">{line.why || "—"}</td>
                  <td className="py-2 pr-3 font-mono text-xs">{line.client_ip || "—"}</td>
                  <td className="py-2 font-mono text-xs break-all">{line.user_agent || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {labChrome() && lines.length > 0 ? (
        <pre className="overflow-x-auto text-xs text-slate-400">
          {JSON.stringify(lines, null, 2)}
        </pre>
      ) : null}
    </section>
  );
}
