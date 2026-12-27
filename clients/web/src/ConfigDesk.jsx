import { useState } from "react";
import { labChrome } from "./labChrome.js";
import { postCommand } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { useQuery } from "grumpy-react";
import { acceptLabel, canSignOff, refuseLabel } from "./configProbe.js";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";
const btn = "rounded-md bg-emerald-700 px-4 py-2 text-sm text-white";
const btnWarn = "rounded-md bg-amber-700 px-4 py-2 text-sm text-white";

export default function ConfigDesk({ actor, setActor, log, note }) {
  const [deviceId, setDeviceId] = useState("station-1");
  const q = useQuery("ConfigProbe", { id: deviceId }, actor);
  const probe = q.data;
  const open = canSignOff(probe);

  async function sign(decision) {
    try {
      const r = await postCommand("SignConfigChange", actor, {
        device_id: deviceId,
        decision,
      });
      note(`SignConfigChange → ${r.status || "ok"}`);
      await q.refetch();
    } catch (e) {
      note(e.message);
    }
  }

  return (
    <OfficialShell
      desk="config"
      title="Config probe"
      actor={actor}
      setActor={setActor}
      log={log}
    >
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Drift waits for a click. Unsigned observed never becomes the baseline.
          SNMP GET is later. No SET.
        </p>
      )}
      <label className="block text-sm text-slate-400">
        Device
        <input
          className={`${inp} mt-1`}
          value={deviceId}
          onChange={(e) => setDeviceId(e.target.value)}
        />
      </label>
      {q.error && (
        <p className="text-sm text-amber-400">{String(q.error.message || q.error)}</p>
      )}
      {probe && (
        <article className="rounded-xl border border-slate-800 p-4 space-y-2">
          <p className="text-xs uppercase tracking-widest text-amber-400">{probe.status}</p>
          <p className="font-mono text-xs text-slate-500 break-all">
            expected {probe.expected_sha256}
          </p>
          <p className="font-mono text-xs text-slate-500 break-all">
            observed {probe.observed_sha256}
          </p>
          {(probe.disagreement?.changed_keys || []).length > 0 && (
            <p className="text-sm text-slate-300">
              changed: {probe.disagreement.changed_keys.join(", ")}
            </p>
          )}
          {probe.sign_off && (
            <p className="text-sm text-slate-400">
              {probe.sign_off.decision} by {probe.sign_off.actor_key_id}
            </p>
          )}
        </article>
      )}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className={btn}
          disabled={!open}
          onClick={() => sign("accept")}
        >
          {acceptLabel()}
        </button>
        <button
          type="button"
          className={btnWarn}
          disabled={!open}
          onClick={() => sign("refuse")}
        >
          {refuseLabel()}
        </button>
      </div>
    </OfficialShell>
  );
}
