import { useEffect, useState } from "react";
import { labChrome } from "./labChrome.js";
import { appHref, isStaticDemo } from "./appHref.js";
import DemoBanner from "./DemoBanner.jsx";
import { publicBoard, screenFromPersonalStatus } from "./viewmodels/personalStatus.js";

async function getQuery(name, params = {}) {
  const q = new URLSearchParams(params);
  const url = `/queries/${name}${q.toString() ? `?${q}` : ""}`;
  const r = await fetch(url, { cache: "no-store" });
  const data = await r.json();
  if (!r.ok) {
    throw new Error(data.message || data.code || r.statusText);
  }
  return data.body;
}

export default function App() {
  const [board, setBoard] = useState(null);
  const [boardErr, setBoardErr] = useState(null);
  const [voterId, setVoterId] = useState("");
  const [ack, setAck] = useState(null);
  const [ackErr, setAckErr] = useState(null);

  useEffect(() => {
    (async () => {
      try {
        const [agg, last, first] = await Promise.all([
          getQuery("PublicAggregates"),
          getQuery("LastNameFrequencies"),
          getQuery("FirstNameFrequencies"),
        ]);
        setBoardErr(null);
        setBoard(publicBoard(agg, last.rows || [], first.rows || []));
      } catch (e) {
        setBoardErr(String(e.message || e));
      }
    })();
  }, []);

  async function onAck(ev) {
    ev.preventDefault();
    setAckErr(null);
    setAck(null);
    try {
      const body = await getQuery("PersonalStatus", { id: voterId.trim() });
      const screen = screenFromPersonalStatus(body);
      if (screen.error) {
        setAckErr(screen.error === "pii_leak" ? "Server leaked a forbidden field." : screen.error);
        return;
      }
      setAck(screen);
    } catch (e) {
      setAckErr(String(e.message || e));
    }
  }

  return (
    <main className="mx-auto max-w-3xl p-6 space-y-10">
      <header>
        <p className="text-xs uppercase tracking-widest text-slate-400">Public board</p>
        <h1 className="text-3xl font-semibold">Election</h1>
        <div className="mt-3">
          <DemoBanner />
        </div>
        {(labChrome() || isStaticDemo()) && (
          <p className="mt-2 text-sm">
            <a className="text-emerald-400 underline" href={appHref("/official")}>
              Official console
            </a>
            {labChrome() && !isStaticDemo() ? (
              <>
                {" · "}
                <a className="text-emerald-400 underline" href="/docs">
                  API docs
                </a>
              </>
            ) : null}
          </p>
        )}
      </header>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="text-lg font-medium">Aggregates</h2>
        {boardErr && <p className="mt-2 text-amber-400">{boardErr}</p>}
        {board && (
          <dl className="mt-4 grid grid-cols-2 gap-4 text-sm">
            <div>
              <dt className="text-slate-400">Active</dt>
              <dd className="text-2xl">{board.active_count}</dd>
            </div>
            <div>
              <dt className="text-slate-400">Removed</dt>
              <dd className="text-2xl">{board.removed_count}</dd>
            </div>
            <div className="col-span-2">
              <dt className="text-slate-400">Freeze cutoff</dt>
              <dd>{board.cutoff_at || "not published"}</dd>
            </div>
          </dl>
        )}
        {board && (
          <div className="mt-6 grid gap-6 md:grid-cols-2">
            <FreqTable title="Last names" rows={board.last_names} k="lastname" />
            <FreqTable title="First names" rows={board.first_names} k="firstname" />
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="text-lg font-medium">Your status</h2>
        <form onSubmit={onAck} className="mt-4 flex gap-2">
          <input
            className="flex-1 rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
            value={voterId}
            onChange={(e) => setVoterId(e.target.value)}
            placeholder="record id"
            autoComplete="off"
          />
          <button
            type="submit"
            className="rounded-md bg-emerald-600 px-4 py-2 text-sm font-medium text-white"
          >
            Check
          </button>
        </form>
        {ackErr && <p className="mt-3 text-amber-400">{ackErr}</p>}
        {ack && (
          <p className="mt-4 text-xl">
            {ack.headline}{" "}
            <span className="block text-sm text-slate-400">{ack.at}</span>
          </p>
        )}
      </section>
    </main>
  );
}

function FreqTable({ title, rows, k }) {
  return (
    <div>
      <h3 className="text-sm font-medium text-slate-300">{title}</h3>
      <table className="mt-2 w-full text-left text-sm">
        <thead>
          <tr className="text-slate-500">
            <th>Name</th>
            <th className="text-right">Count</th>
          </tr>
        </thead>
        <tbody>
          {(rows || []).map((row) => (
            <tr key={row[k]} className="border-t border-slate-800">
              <td className="py-1">{row[k]}</td>
              <td className="py-1 text-right">{row.count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
