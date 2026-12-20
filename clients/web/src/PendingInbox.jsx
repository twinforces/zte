import { seatAlreadySigned } from "./pendingInbox.js";

export default function PendingInbox({ pending, actor, onRefresh, onEndorse }) {
  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-medium">Pending proposals</h2>
        <button type="button" className="text-sm text-slate-400" onClick={onRefresh}>
          Refresh
        </button>
      </div>
      <ul className="mt-3 space-y-2 text-sm">
        {pending.length === 0 && <li className="text-slate-500">None</li>}
        {pending.map((p) => (
          <li
            key={p.id}
            className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-slate-950 p-3"
          >
            <span>
              {p.command_name} {p.signatures}/{p.m} seats {(p.signed_seat_ids || []).join(", ")}
              <span className="block font-mono text-xs text-slate-500">{p.id}</span>
            </span>
            {seatAlreadySigned(p, actor) ? (
              <span className="text-xs text-slate-500">already signed</span>
            ) : (
              <button
                type="button"
                className="rounded-md bg-emerald-600 px-3 py-1 text-white"
                onClick={() => onEndorse(p.id)}
              >
                Endorse as {actor}
              </button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
