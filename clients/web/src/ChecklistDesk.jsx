import { useState } from "react";
import { labChrome } from "./labChrome.js";
import { postCommand } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { useQuery } from "grumpy-react";
import { listsFromQuery } from "./phaseChecklists.js";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";
const btn = "rounded-md bg-emerald-700 px-3 py-1 text-sm text-white";

export default function ChecklistDesk({ actor, setActor, log, note }) {
  const [overlay, setOverlay] = useState("product");
  const [precinct, setPrecinct] = useState("*");
  const listQ = useQuery(
    "PhaseChecklists",
    { overlay, precinct_id: precinct },
    actor,
  );
  const view = listsFromQuery(listQ.data);
  const phases = view.error ? [] : view.phases || [];

  async function tick(phaseId, itemId, checked) {
    try {
      const r = await postCommand("CheckPhaseItem", actor, {
        overlay_id: overlay,
        precinct_id: precinct,
        phase_id: phaseId,
        item_id: itemId,
        checked,
      });
      note(`CheckPhaseItem → ${r.checked ? "checked" : "cleared"}`);
      await listQ.refetch();
    } catch (e) {
      note(e.message);
    }
  }

  return (
    <OfficialShell
      desk="checklists"
      title="Phase checklists"
      actor={actor}
      setActor={setActor}
      log={log}
    >
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Five phases. County overlay is a JSON file, not a product fork. A tick
          names who claimed the work. It is not proof. False ticks are DETECTED.
        </p>
      )}
      <div className="grid gap-3 md:grid-cols-2">
        <label className="text-sm text-slate-300">
          Overlay
          <select
            className={`${inp} mt-1`}
            value={overlay}
            onChange={(ev) => setOverlay(ev.target.value)}
          >
            <option value="product">Product</option>
            <option value="nh">New Hampshire</option>
          </select>
        </label>
        <label className="text-sm text-slate-300">
          Precinct
          <input
            className={`${inp} mt-1`}
            value={precinct}
            onChange={(ev) => setPrecinct(ev.target.value)}
          />
        </label>
      </div>
      {!view.error && (
        <p className="font-mono text-sm text-slate-300">
          {view.label} · remaining {view.remaining_count} of {view.item_count}
        </p>
      )}
      {view.error && (
        <p className="text-sm text-amber-400">{view.error}</p>
      )}
      {phases.map((phase) => (
        <section
          key={phase.id}
          className="rounded-xl border border-slate-800 p-4 space-y-3"
        >
          <h2 className="text-lg font-medium">
            {phase.label}{" "}
            <span className="font-mono text-sm text-slate-400">
              {phase.checked_count ?? 0}/{phase.item_count ?? (phase.items || []).length}
            </span>
          </h2>
          <ul className="space-y-2">
            {(phase.items || []).map((item) => (
              <li key={item.id} className="flex gap-3 text-sm">
                <input
                  type="checkbox"
                  className="mt-1"
                  checked={Boolean(item.checked)}
                  onChange={(ev) => tick(phase.id, item.id, ev.target.checked)}
                />
                <div>
                  <p className="text-slate-200">{item.text}</p>
                  <p className="font-mono text-xs text-slate-500">
                    {item.id} · {item.source}
                    {item.check?.actor_key_id
                      ? ` · ${item.check.actor_key_id}`
                      : ""}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </section>
      ))}
      <button type="button" className={btn} onClick={() => listQ.refetch()}>
        Reload
      </button>
    </OfficialShell>
  );
}
