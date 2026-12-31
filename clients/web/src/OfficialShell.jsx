import { useEffect, useState } from "react";
import { useQuery } from "grumpy-react";
import { labChrome, labSuffix } from "./labChrome.js";
import { appHref } from "./appHref.js";
import DemoBanner from "./DemoBanner.jsx";
import { pendingLabel } from "./endorsementPolicy.js";
import { SEATS } from "./officialApi.js";
import RecordHistory from "./RecordHistory.jsx";
import {
  defaultWhat,
  defaultWhy,
  readStoredWhy,
  resolveWhy,
  setAuditSlot,
  whyIsCustom,
  writeStoredWhy,
} from "./auditTrail.js";
import { panelFromSignedHash } from "./signedHashValidation.js";
import { DESKS, roleFromKey, visibleDesks } from "./deskAccess.js";

const trailInp =
  "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";
const trailRo = `${trailInp} text-slate-400`;

export default function OfficialShell({
  desk,
  title,
  actor,
  setActor,
  log,
  children,
  schemaName,
}) {
  const q = labSuffix();
  const matrixQ = useQuery("CommandMatrix", {}, actor);
  const keyQ = useQuery("HardwareKey", { id: actor }, actor);
  const role = roleFromKey(keyQ.data).role || "official";
  const navDesks = visibleDesks(matrixQ.data, role);
  const hashQ = useQuery("SignedHashValidation", {}, actor);
  const hash = panelFromSignedHash(hashQ.data);
  const policy = matrixQ.data?.endorsement_policy;
  const what = defaultWhat(desk, schemaName);
  const storage = typeof sessionStorage === "undefined" ? null : sessionStorage;
  const [why, setWhy] = useState(() => {
    const sess = readStoredWhy(storage);
    return resolveWhy(what, sess.why, sess.edited);
  });

  useEffect(() => {
    const sess = readStoredWhy(storage);
    if (!sess.edited) setWhy(defaultWhy(what));
  }, [what, storage]);

  useEffect(() => {
    setAuditSlot({ who: actor, what, why });
    return () => setAuditSlot({});
  }, [actor, what, why]);

  function onWhy(ev) {
    const next = ev.target.value;
    setWhy(next);
    writeStoredWhy(storage, next, whyIsCustom(next, what));
  }

  return (
    <main className="mx-auto max-w-6xl space-y-8 p-6">
      <DemoBanner />
      <header className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-widest text-amber-400">Official console</p>
            <h1 className="text-3xl font-semibold">{title}</h1>
            {labChrome() && (
              <p className="mt-2 text-slate-300">
                Roll mutations wait for {pendingLabel(policy)}. Ballot definition is a government
                clerk task. Seat id still stands in for PIV.
              </p>
            )}
            <nav className="mt-4 flex flex-wrap gap-2 text-sm">
              {navDesks.map((d) => (
                <a
                  key={d.id}
                  href={appHref(`${d.href}${q}`)}
                  className={
                    d.id === desk
                      ? "rounded-md bg-emerald-700 px-3 py-1 text-white"
                      : "rounded-md bg-slate-900 px-3 py-1 text-slate-300 ring-1 ring-slate-700"
                  }
                >
                  {d.label}
                </a>
              ))}
            </nav>
          </div>
          <label className="text-sm">
            Actor seat
            <select
              className="ml-2 rounded-md bg-slate-900 px-2 py-1 ring-1 ring-slate-700"
              value={actor}
              onChange={(e) => setActor(e.target.value)}
            >
              {SEATS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="grid gap-3 rounded-lg border border-slate-800 bg-slate-900 p-3 sm:grid-cols-3">
          <label className="block text-xs text-slate-400">
            Who
            <input className={`mt-1 ${trailRo}`} value={actor} readOnly />
          </label>
          <label className="block text-xs text-slate-400">
            What
            <input className={`mt-1 ${trailRo}`} value={what} readOnly />
          </label>
          <label className="block text-xs text-slate-400">
            Why
            <input
              className={`mt-1 ${trailInp}`}
              value={why}
              onChange={onWhy}
              placeholder={what}
            />
          </label>
        </div>
        {hash && !hash.error && (
          <section className="rounded-lg border border-slate-800 bg-slate-950 p-3">
            <h2 className="text-xs uppercase tracking-widest text-amber-400">
              Signed hash validation
            </h2>
            <p className="mt-1 text-xs text-slate-500">{hash.standard}</p>
            <p className="mt-1 break-all font-mono text-xs text-slate-300">{hash.report_sha256}</p>
            {hash.dont_know_binaries.length > 0 && (
              <p className="mt-1 text-xs text-slate-500">
                Don't Know binaries: {hash.dont_know_binaries.join(", ")}
              </p>
            )}
          </section>
        )}
      </header>
      {labChrome() && log ? <p className="text-sm text-emerald-400">{log}</p> : null}
      {children}
      <RecordHistory actor={actor} />
      {labChrome() ? (
        <p className="text-xs text-slate-500">
          There is no hard-delete control. That would be a bug.{" "}
          <a className="underline" href={appHref(`/${q}`)}>
            Public board
          </a>
          {" · "}
          <a className="underline" href="/docs">
            API docs
          </a>
        </p>
      ) : (
        <p className="text-xs text-slate-500">
          <a className="underline" href={appHref("/")}>
            Public board
          </a>
        </p>
      )}
    </main>
  );
}
