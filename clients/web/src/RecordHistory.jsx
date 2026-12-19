import { useEffect, useState } from "react";
import { labChrome } from "./labChrome.js";
import { getQuery } from "./officialApi.js";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";

export default function RecordHistory({ actor, recordId = "", note }) {
  const [id, setId] = useState(recordId);
  const [lines, setLines] = useState([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    setId(recordId);
  }, [recordId]);

  useEffect(() => {
    if (!id || !actor) {
      setLines([]);
      return;
    }
    let cancelled = false;
    getQuery("RecordHistory", { id }, actor)
      .then((body) => {
        if (!cancelled) {
          setLines(body.lines || []);
          setErr("");
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setLines([]);
          setErr(e.message);
          if (note) note(e.message);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [actor, id, note]);

  async function onSubmit(ev) {
    ev.preventDefault();
    if (!id) return;
    try {
      const body = await getQuery("RecordHistory", { id }, actor);
      setLines(body.lines || []);
      setErr("");
    } catch (e) {
      setLines([]);
      setErr(e.message);
      if (note) note(e.message);
    }
  }

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
      <h2 className="text-lg font-medium">Record history</h2>
      <p className="text-sm text-slate-400">
        Who (card), what (fact type), when (UTC), why (reason). Facts that mention
        this id. Not an overwrite of one Fabric key.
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
                <th className="py-1">Why</th>
              </tr>
            </thead>
            <tbody>
              {lines.map((line) => (
                <tr key={line.fact_id} className="border-t border-slate-800 align-top">
                  <td className="py-2 pr-3 font-mono text-xs">{line.when || "—"}</td>
                  <td className="py-2 pr-3">{line.who || "—"}</td>
                  <td className="py-2 pr-3">{line.what || "—"}</td>
                  <td className="py-2">{line.why || "—"}</td>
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
