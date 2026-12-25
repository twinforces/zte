import { useMemo, useState } from "react";
import { labChrome } from "./labChrome.js";
import { objectSrc } from "./appHref.js";
import { partyFor, postCommand, SEATS } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { useQuery } from "grumpy-react";
import { marksFromFills } from "./marksFromFills.js";

const btn = "rounded-md bg-emerald-700 px-3 py-1.5 text-sm text-white";
const btnMuted = "rounded-md bg-slate-800 px-3 py-1.5 text-sm text-slate-100 ring-1 ring-slate-600";
const CLASSES = ["overvote", "undervote", "unreadable", "non-vote"];

export default function MarksDesk({ actor, setActor, log, note }) {
  const q = useQuery("MarginalMarkQueue", {}, actor);
  const galQ = useQuery("CloseContestGallery", {}, actor);
  const latQ = useQuery("LogicAndAccuracy", {}, actor);
  const sheets = q.data?.sheets || [];
  const counts = q.data?.class_counts || {};
  const [filter, setFilter] = useState("");
  const [contestId, setContestId] = useState("");
  const gallery = galQ.data || {};
  const lat = latQ.data || {};
  const shown = useMemo(() => {
    if (!filter) return sheets;
    return sheets.filter((s) => (s.classes || []).includes(filter));
  }, [sheets, filter]);
  const contestOvals = useMemo(() => {
    const rows = gallery.ovals || [];
    if (!contestId) return rows;
    return rows.filter((o) => o.contest_id === contestId);
  }, [gallery.ovals, contestId]);

  async function run(name, body) {
    try {
      const r = await postCommand(name, actor, body);
      note(`${name} → ${r.status || "ok"}`);
      await q.refetch();
      await galQ.refetch();
      await latQ.refetch();
    } catch (e) {
      note(e.message);
    }
  }

  return (
    <OfficialShell desk="marks" title="Mark station" actor={actor} setActor={setActor} log={log}>
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Overvote, undervote, unreadable (fill on the knob), and non-vote (a mark that
          lost). Two different-party seats. Split is DETECTED. No silent majority. No OCR.
          Seat {SEATS.join(" / ")}.
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button type="button" className={!filter ? btn : btnMuted} onClick={() => setFilter("")}>
          all {sheets.length}
        </button>
        {CLASSES.map((c) => (
          <button
            key={c}
            type="button"
            className={filter === c ? btn : btnMuted}
            onClick={() => setFilter(c)}
          >
            {c} {counts[c] ?? 0}
          </button>
        ))}
      </div>
      {shown.length === 0 && (
        <p className="text-sm text-slate-500">No sheets in this class. Commit a light tick or an overvote.</p>
      )}
      <div className="grid gap-3">
        {shown.map((sheet) => (
          <StationCard key={sheet.printed_code} sheet={sheet} actor={actor} run={run} />
        ))}
      </div>
      <h2 className="text-lg font-medium">Close-contest gallery</h2>
      <p className="text-sm text-slate-400">
        Every oval in a contest, including non-votes. Dunes 1-vote races live here.
      </p>
      <label className="text-sm text-slate-300">
        Contest
        <select
          className="ml-2 rounded-md bg-slate-950 px-2 py-1 ring-1 ring-slate-700"
          value={contestId}
          onChange={(ev) => setContestId(ev.target.value)}
        >
          <option value="">all</option>
          {(gallery.contests || []).map((id) => (
            <option key={id} value={id}>
              {id}
            </option>
          ))}
        </select>
      </label>
      {contestOvals.length === 0 && (
        <p className="text-sm text-slate-500">No ovals yet.</p>
      )}
      <ul className="grid gap-2 md:grid-cols-2">
        {contestOvals.map((o) => (
          <li
            key={`${o.printed_code}-${o.option_id}`}
            className="rounded-xl border border-slate-800 p-3 text-sm"
          >
            <p className="font-mono">
              {o.printed_code} · {o.option_id}
            </p>
            <p className="text-xs uppercase tracking-widest text-amber-400">{o.class}</p>
            <p className="text-slate-400">
              fill {o.fill} · {o.contest_id}
            </p>
            {o.oriented_png_sha256 ? (
              <img
                src={objectSrc(o.oriented_png_sha256)}
                alt={`${o.option_id} on ${o.printed_code}`}
                className="mt-2 max-h-40 w-auto rounded-md bg-white"
              />
            ) : null}
          </li>
        ))}
      </ul>
      <h2 className="text-lg font-medium">Logic and accuracy</h2>
      <p className="text-sm text-slate-400">
        Published hashes of occupancy wires. Zero when every oval is no_mark. Not a
        results tape.
      </p>
      <p className="font-mono text-sm text-slate-300">
        kind {lat.kind || "—"} · sheets {lat.sheet_count ?? 0} · {lat.zero ? "zero" : "test deck"}
      </p>
      {lat.report_sha256 && (
        <p className="break-all font-mono text-xs text-slate-500">{lat.report_sha256}</p>
      )}
    </OfficialShell>
  );
}

function StationCard({ sheet, actor, run }) {
  const options = sheet.options || [];
  const fills = sheet.fills || {};
  const [threshold, setThreshold] = useState(Number(sheet.mark_fill_threshold || 0.1));
  const [picks, setPicks] = useState(() =>
    Object.keys(fills).length
      ? marksFromFills(fills, Number(sheet.mark_fill_threshold || 0.1))
      : Object.fromEntries(options.map((o) => [o.option_id, "no_mark"])),
  );
  const sha = sheet.oriented_png_sha256;
  const ovalClass = Object.fromEntries(
    (sheet.contests || []).flatMap((c) =>
      (c.ovals || []).map((o) => [o.option_id, o.class]),
    ),
  );

  function setPick(oid, state) {
    setPicks((prev) => ({ ...prev, [oid]: state }));
  }

  function applyThreshold(next) {
    const kn = Number(next);
    setThreshold(kn);
    if (Object.keys(fills).length) setPicks(marksFromFills(fills, kn));
  }

  return (
    <article className="grid gap-3 rounded-xl border border-slate-800 p-4 md:grid-cols-2">
      <div>
        <p className="mb-1 font-mono text-sm">{sheet.printed_code}</p>
        <p className="mb-2 text-xs uppercase tracking-widest text-amber-400">
          {(sheet.classes || []).join(" · ") || sheet.status}
        </p>
        {sha ? (
          <img
            src={objectSrc(sha)}
            alt={`oriented ballot ${sheet.printed_code}`}
            className="max-h-[28rem] w-auto rounded-md bg-white"
          />
        ) : (
          <p className="text-sm text-slate-500">No oriented PNG yet.</p>
        )}
      </div>
      <div className="space-y-3">
        {(sheet.contests || []).map((c) => (
          <p key={c.contest_id || "contest"} className="text-xs text-slate-400">
            {c.contest_id || "contest"} · vote for {c.vote_for} · {c.class} · marks{" "}
            {c.mark_count}
          </p>
        ))}
        <label className="block text-sm text-slate-300">
          Fill threshold {Math.round(threshold * 100)}%
          <input
            type="range"
            min="0.05"
            max="0.5"
            step="0.01"
            value={threshold}
            className="mt-1 w-full"
            onChange={(ev) => applyThreshold(ev.target.value)}
          />
        </label>
        {options.map((opt) => (
          <div key={opt.option_id} className="flex flex-wrap items-center gap-2 text-sm">
            <span className="min-w-[6rem] font-mono">
              {opt.option_id}
              {opt.contest_id ? ` · ${opt.contest_id}` : ""}
              {fills[opt.option_id] != null ? ` · fill ${(fills[opt.option_id] * 100).toFixed(0)}%` : ""}
              {ovalClass[opt.option_id] ? ` · ${ovalClass[opt.option_id]}` : ""}
            </span>
            <button
              type="button"
              className={picks[opt.option_id] === "mark" ? btn : btnMuted}
              onClick={() => setPick(opt.option_id, "mark")}
            >
              mark
            </button>
            <button
              type="button"
              className={picks[opt.option_id] === "no_mark" ? btn : btnMuted}
              onClick={() => setPick(opt.option_id, "no_mark")}
            >
              no mark
            </button>
          </div>
        ))}
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className={btn}
            onClick={() =>
              run("RecordBallotInterpretation", {
                printed_code: sheet.printed_code,
                party_id: partyFor(actor),
                marks: options.map((o) => ({
                  option_id: o.option_id,
                  state: picks[o.option_id] || "no_mark",
                })),
              })
            }
          >
            Record my interpretation
          </button>
        </div>
        <ul className="text-xs text-slate-400">
          {(sheet.interpretations || []).map((row) => (
            <li key={row.actor_key_id}>
              {row.actor_key_id} ({row.party_id}):{" "}
              {(row.marks || []).map((m) => `${m.option_id}=${m.state}`).join(", ")}
            </li>
          ))}
        </ul>
        {sheet.disagreement && (
          <p className="text-sm text-rose-300">{sheet.disagreement.summary}</p>
        )}
      </div>
    </article>
  );
}
