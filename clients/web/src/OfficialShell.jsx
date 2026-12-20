import { labChrome, labSuffix } from "./labChrome.js";
import { SEATS } from "./officialApi.js";
import RecordHistory from "./RecordHistory.jsx";

const DESKS = [
  { id: "hub", href: "/official", label: "Desks" },
  { id: "register", href: "/official/register", label: "Register" },
  { id: "create", href: "/official/create", label: "Create" },
  { id: "ballotdesign", href: "/official/ballotdesign", label: "Design" },
  { id: "clerks", href: "/official/clerks", label: "Clerks" },
  { id: "schema", href: "/official/schema", label: "Catalog" },
];

export default function OfficialShell({ desk, title, actor, setActor, log, children }) {
  const q = labSuffix();
  return (
    <main className="mx-auto max-w-6xl space-y-8 p-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-widest text-amber-400">Official console</p>
          <h1 className="text-3xl font-semibold">{title}</h1>
          {labChrome() && (
            <p className="mt-2 text-slate-300">
              Roll mutations are 3-of-5. Ballot definition is a government clerk task. Seat id still
              stands in for PIV.
            </p>
          )}
          <nav className="mt-4 flex flex-wrap gap-2 text-sm">
            {DESKS.map((d) => (
              <a
                key={d.id}
                href={`${d.href}${q}`}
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
      </header>
      {labChrome() && log ? <p className="text-sm text-emerald-400">{log}</p> : null}
      {children}
      <RecordHistory actor={actor} />
      {labChrome() ? (
        <p className="text-xs text-slate-500">
          There is no hard-delete control. That would be a bug.{" "}
          <a className="underline" href={`/${q}`}>
            Public board
          </a>
          {" · "}
          <a className="underline" href="/docs">
            API docs
          </a>
        </p>
      ) : (
        <p className="text-xs text-slate-500">
          <a className="underline" href="/">
            Public board
          </a>
        </p>
      )}
    </main>
  );
}
