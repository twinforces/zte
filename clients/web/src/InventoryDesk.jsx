import OfficialShell from "./OfficialShell.jsx";
import { labChrome, labSuffix } from "./labChrome.js";
import { appHref } from "./appHref.js";
import { useQuery } from "grumpy-react";

function markLine(marks) {
  return (marks || [])
    .map((m) => `${m.option_id}=${m.state}`)
    .join(" · ");
}

function bitLine(bits) {
  if (!bits || !bits.length) return "none";
  return bits.map((b) => `${b.option_id}: ${b.from} → ${b.to}`).join(" · ");
}

export default function InventoryDesk({ actor, setActor, log }) {
  const invQ = useQuery("CardInventory", {}, actor);
  const closeQ = useQuery("PrecinctClose", {}, actor);
  const logQ = useQuery("AdjudicationLog", {}, actor);
  const margQ = useQuery("MarginalMarkQueue", {}, actor);
  const boxes = invQ.data?.boxes || [];
  const close = closeQ.data || {};
  const entries = logQ.data?.entries || [];
  const marginal = margQ.data?.sheets || [];
  const people = close.people || {};
  const sheets = close.sheets || {};

  return (
    <OfficialShell
      desk="inventory"
      title="Box inventory and adjudication log"
      actor={actor}
      setActor={setActor}
      log={log}
    >
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Tote, ScanStation, pass, unique U. Persons ≈ paper ≈ processed. Never a
          scanner contest total. Two-party occupancy changes are a log; paper stays.
        </p>
      )}
      <section className="grid gap-3 md:grid-cols-2">
        <div className="rounded-xl border border-slate-800 p-4">
          <h2 className="text-lg font-medium">People</h2>
          <p className="mt-2 font-mono text-sm text-slate-300">
            checked in {people.checked_in ?? 0} · successful {people.successful_votes ?? 0} ·
            remainder {people.remainder ?? 0} · {people.balanced ? "balanced" : "open"}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 p-4">
          <h2 className="text-lg font-medium">Sheets</h2>
          <p className="mt-2 font-mono text-sm text-slate-300">
            supplied {sheets.supplied ?? 0} · counted {sheets.cast_counted ?? 0} ·
            unused {sheets.unused ?? 0} · remainder {sheets.remainder ?? 0} ·{" "}
            {sheets.balanced ? "balanced" : "open"}
          </p>
          <p className="mt-1 text-xs text-slate-500">Not contest totals.</p>
        </div>
      </section>
      <h2 className="text-lg font-medium">Card boxes</h2>
      <p className="text-sm text-slate-400">
        {invQ.data?.sheet_count ?? 0} sheets in {invQ.data?.box_count ?? 0} boxes.
      </p>
      {boxes.length === 0 && (
        <p className="text-sm text-slate-500">No committed sheets yet.</p>
      )}
      {boxes.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-900 text-slate-400">
              <tr>
                <th className="px-3 py-2">Tote</th>
                <th className="px-3 py-2">ScanStation</th>
                <th className="px-3 py-2">Pass</th>
                <th className="px-3 py-2">Sheets</th>
                <th className="px-3 py-2">U</th>
              </tr>
            </thead>
            <tbody>
              {boxes.map((box) => (
                <tr
                  key={`${box.container_id}|${box.device_id}|${box.scan_pass}`}
                  className="border-t border-slate-800"
                >
                  <td className="px-3 py-2 font-mono">{box.container_id}</td>
                  <td className="px-3 py-2 font-mono">{box.device_id}</td>
                  <td className="px-3 py-2 font-mono">{box.scan_pass}</td>
                  <td className="px-3 py-2">{box.sheet_count}</td>
                  <td className="px-3 py-2 font-mono text-xs">
                    {(box.printed_codes || []).join(" ")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <h2 className="text-lg font-medium">Mark station</h2>
      <p className="text-sm text-slate-400">
        Overvote, undervote, unreadable, non-vote. Two-party occupancy on the Marks
        desk. No OCR.
      </p>
      <p className="text-sm text-slate-300">
        {margQ.data?.sheet_count ?? 0} sheets.{" "}
        <a className="text-emerald-400 underline" href={appHref(`/official/marks${labSuffix()}`)}>
          Open station
        </a>
      </p>
      {marginal.length === 0 && (
        <p className="text-sm text-slate-500">None in the station queue.</p>
      )}
      <ul className="space-y-1 text-sm text-slate-300">
        {marginal.map((row) => (
          <li key={row.printed_code}>
            <span className="font-mono">{row.printed_code}</span>
            {(row.classes || []).length
              ? ` · ${(row.classes || []).join(" · ")}`
              : (row.ovals || []).map((o) => (
                  <span key={o.option_id}>
                    {" "}
                    · {o.option_id} fill {o.fill}
                  </span>
                ))}
          </li>
        ))}
      </ul>
      <h2 className="text-lg font-medium">Adjudication log</h2>
      <p className="text-sm text-slate-400">
        Original occupancy vs two-party readings. Remake would be new paper. This is
        the on-screen log.
      </p>
      {entries.length === 0 && (
        <p className="text-sm text-slate-500">No interpretations yet. Record them on Cure.</p>
      )}
      <div className="grid gap-3">
        {entries.map((row) => (
          <article
            key={row.printed_code}
            className="rounded-xl border border-slate-800 p-4 space-y-2"
          >
            <p className="font-mono text-sm">{row.printed_code}</p>
            <p className="text-xs uppercase tracking-widest text-amber-400">{row.status}</p>
            <p className="text-sm text-slate-300">
              Original: {markLine(row.original_marks) || "none"}
            </p>
            <p className="text-sm text-slate-300">Changed bits: {bitLine(row.changed_bits)}</p>
            {(row.interpretations || []).map((r) => (
              <p key={`${r.actor_key_id}-${r.recorded_at}`} className="text-sm text-slate-400">
                {r.party_id} · {r.actor_key_id}: {markLine(r.marks)}
              </p>
            ))}
            {row.disagreement && (
              <p className="text-sm text-rose-300">{row.disagreement.summary}</p>
            )}
          </article>
        ))}
      </div>
    </OfficialShell>
  );
}
