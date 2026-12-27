import { useState } from "react";
import { labChrome } from "./labChrome.js";
import { postCommand } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { useQuery } from "grumpy-react";
import { acceptLabel, canSignOff, refuseLabel } from "./configProbe.js";
import {
  WALK_FIELDS,
  dontKnowFirmwareLabel,
  factsFromWalk,
  sha256Hex,
} from "./hardwareInventory.js";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";
const btn = "rounded-md bg-emerald-700 px-4 py-2 text-sm text-white";
const btnWarn = "rounded-md bg-amber-700 px-4 py-2 text-sm text-white";

const EMPTY = Object.fromEntries(WALK_FIELDS.map(([key]) => [key, ""]));

export default function HardwareDesk({ actor, setActor, log, note }) {
  const [deviceId, setDeviceId] = useState("epson-47");
  const [fields, setFields] = useState(EMPTY);
  const [pngSha, setPngSha] = useState("");
  const [photoName, setPhotoName] = useState("");
  const probeQ = useQuery("ConfigProbe", { id: deviceId }, actor);
  const invQ = useQuery("HardwareInventory", {}, actor);
  const probe = probeQ.data;
  const open = canSignOff(probe);

  async function onPhoto(ev) {
    const file = ev.target.files && ev.target.files[0];
    if (!file) {
      setPngSha("");
      setPhotoName("");
      return;
    }
    const hex = await sha256Hex(await file.arrayBuffer());
    setPngSha(hex);
    setPhotoName(file.name);
  }

  async function walk() {
    try {
      const r = await postCommand("RecordObservedConfig", actor, {
        device_id: deviceId,
        facts: factsFromWalk(fields, pngSha),
      });
      note(`RecordObservedConfig → ${r.status || "ok"}`);
      await Promise.all([probeQ.refetch(), invQ.refetch()]);
    } catch (e) {
      note(e.message);
    }
  }

  async function sign(decision) {
    try {
      const r = await postCommand("SignConfigChange", actor, {
        device_id: deviceId,
        decision,
      });
      note(`SignConfigChange → ${r.status || "ok"}`);
      await Promise.all([probeQ.refetch(), invQ.refetch()]);
    } catch (e) {
      note(e.message);
    }
  }

  const items = invQ.data?.items || [];

  return (
    <OfficialShell
      desk="hardware"
      title="Hardware inventory"
      actor={actor}
      setActor={setActor}
      log={log}
    >
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Type the about box. Photograph the glass. Do not OCR. Blank firmware is{" "}
          {dontKnowFirmwareLabel()}. First walk is disagreed until Accept.
        </p>
      )}
      <label className="block text-sm text-slate-400">
        Device
        <input
          className={`${inp} mt-1`}
          value={deviceId}
          onChange={(e) => setDeviceId(e.target.value)}
          autoComplete="off"
        />
      </label>
      <div className="grid gap-3 md:grid-cols-2">
        {WALK_FIELDS.map(([key, label]) => (
          <label key={key} className="block text-sm text-slate-400">
            {label}
            {key === "firmware" ? ` (${dontKnowFirmwareLabel()} if blank)` : ""}
            <input
              className={`${inp} mt-1`}
              value={fields[key]}
              onChange={(e) => setFields({ ...fields, [key]: e.target.value })}
              autoComplete="off"
              inputMode={key === "firmware" || key === "version" ? "numeric" : "text"}
            />
          </label>
        ))}
      </div>
      <label className="block text-sm text-slate-400">
        Photo of the glass or asset tag
        <input
          className={`${inp} mt-1`}
          type="file"
          accept="image/*"
          capture="environment"
          onChange={onPhoto}
        />
      </label>
      {pngSha && (
        <p className="break-all font-mono text-xs text-slate-500">
          {photoName} png_sha256 {pngSha}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button type="button" className={btn} onClick={walk}>
          Record this walk
        </button>
        <button type="button" className={btn} disabled={!open} onClick={() => sign("accept")}>
          {acceptLabel()}
        </button>
        <button type="button" className={btnWarn} disabled={!open} onClick={() => sign("refuse")}>
          {refuseLabel()}
        </button>
      </div>
      {probeQ.error && !String(probeQ.error.message || "").includes("unknown") && (
        <p className="text-sm text-amber-400">{String(probeQ.error.message || probeQ.error)}</p>
      )}
      {probe && (
        <p className="text-sm text-slate-400">
          {probe.device_id}: {probe.status}
          {probe.sign_off ? ` · ${probe.sign_off.decision}` : ""}
        </p>
      )}
      <section className="space-y-2">
        <h2 className="text-sm font-medium text-slate-300">Public report rows</h2>
        {items.length === 0 && <p className="text-sm text-slate-500">No walks yet.</p>}
        {items.map((row) => (
          <article
            key={row.device_id}
            className="rounded-xl border border-slate-800 p-4 text-sm space-y-1"
          >
            <p className="font-medium">
              {row.device_id}{" "}
              <span className="text-xs uppercase tracking-widest text-amber-400">{row.status}</span>
            </p>
            <p className="text-slate-400">
              {row.manufacturer || "—"} · {row.model || row.component_name || "—"} · serial{" "}
              {row.serial || "—"}
            </p>
            <p className="text-slate-400">
              firmware {row.dont_know_firmware ? dontKnowFirmwareLabel() : row.firmware}
            </p>
            {row.png_sha256 && (
              <p className="break-all font-mono text-xs text-slate-500">png {row.png_sha256}</p>
            )}
          </article>
        ))}
      </section>
    </OfficialShell>
  );
}
