import { useMemo, useState } from "react";
import { labChrome } from "./labChrome.js";
import { postCommand, SEATS } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { useQuery } from "grumpy-react";
import { marksFromFills } from "./marksFromFills.js";
import { suggestTypedNames } from "./writeInNames.js";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";
const btn = "rounded-md bg-emerald-700 px-3 py-1.5 text-sm text-white";
const btnMuted = "rounded-md bg-slate-800 px-3 py-1.5 text-sm text-slate-100 ring-1 ring-slate-600";

export default function CureDesk({ actor, setActor, log, note }) {
  const q = useQuery("MailEnvelopeQueue", {}, actor);
  const reviewQ = useQuery("BallotReviewQueue", {}, actor);
  const uncountableQ = useQuery("UncountableSheets", {}, actor);
  const disagreeQ = useQuery("CounterDisagreement", {}, actor);
  const writeinQ = useQuery("WriteInCureQueue", {}, actor);
  const policy = q.data?.cure_policy || {};
  const envelopes = q.data?.envelopes || [];
  const sheets = reviewQ.data?.sheets || [];
  const uncountable = uncountableQ.data?.sheets || [];
  const counterUncountable = disagreeQ.data?.uncountable || [];
  const writeins = writeinQ.data?.crops || [];
  const typedNames = writeinQ.data?.typed_names || [];

  async function run(name, body) {
    try {
      const r = await postCommand(name, actor, body);
      note(`${name} → ${r.status || "ok"}`);
      await q.refetch();
      await reviewQ.refetch();
      await uncountableQ.refetch();
      await disagreeQ.refetch();
      await writeinQ.refetch();
    } catch (e) {
      note(e.message);
    }
  }

  async function receive(ev) {
    ev.preventDefault();
    const form = ev.target;
    await run("RecordMailReceived", {
      person_id: form.person_id.value.trim(),
      printed_code: form.printed_code.value.trim(),
    });
    form.reset();
  }

  return (
    <OfficialShell desk="cure" title="Envelope review and cure" actor={actor} setActor={setActor} log={log}>
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Envelope vs registration specimen, not ovals. Obvious match is one official.
          A mismatch needs {policy.mismatch_reviewers || 2} different keys
          {policy.distinct_parties ? " from different parties" : ""}. Challenged voters
          have {policy.cure_days_after_election || 21} days after the election (ORS 254.431).
          Scanners always persist images. Counters are what cannot commit occupancy.
          Each reviewer records their own interpretation of the right-way-up sheet.
          Staff may contact the voter. Do not OCR handwriting.
        </p>
      )}
      <form className="grid gap-3 rounded-xl border border-slate-800 p-4 md:grid-cols-3" onSubmit={receive}>
        <label className="text-sm">
          Person id
          <input name="person_id" className={`${inp} mt-1`} defaultValue="ann" />
        </label>
        <label className="text-sm">
          Envelope U
          <input name="printed_code" className={`${inp} mt-1`} defaultValue="Um" />
        </label>
        <div className="flex items-end">
          <button type="submit" className={btn}>
            Record received
          </button>
        </div>
      </form>
      <p className="text-xs text-slate-500">
        Reviewer affiliation on the command is the worker&apos;s party for the bipartisan
        second look. Seat {SEATS.join(" / ")}.
      </p>
      <div className="overflow-x-auto rounded-xl border border-slate-800">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-slate-900 text-slate-400">
            <tr>
              <th className="px-3 py-2 font-medium">U</th>
              <th className="px-3 py-2 font-medium">person</th>
              <th className="px-3 py-2 font-medium">status</th>
              <th className="px-3 py-2 font-medium">reviews</th>
              <th className="px-3 py-2 font-medium">actions</th>
            </tr>
          </thead>
          <tbody>
            {envelopes.length === 0 && (
              <tr>
                <td className="px-3 py-4 text-slate-500" colSpan={5}>
                  No mail envelopes. Record received, then T1.
                </td>
              </tr>
            )}
            {envelopes.map((env) => (
              <tr key={env.printed_code} className="border-t border-slate-800 align-top">
                <td className="px-3 py-2 font-mono">{env.printed_code}</td>
                <td className="px-3 py-2">{env.person_id}</td>
                <td className="px-3 py-2">{env.status}</td>
                <td className="px-3 py-2 text-slate-400">
                  {(env.reviews || [])
                    .map((r) => `T${r.tier || 1} ${r.outcome} ${r.party_id}`)
                    .join(" · ") || "—"}
                  <p className="mt-1 text-xs">envelope image PLACEHOLDER · OCVR specimen PLACEHOLDER</p>
                </td>
                <td className="px-3 py-2">
                  <div className="flex flex-wrap gap-1">
                    {env.status === "received" && (
                      <>
                        <button
                          type="button"
                          className={btn}
                          onClick={() =>
                            run("RecordSignatureReview", {
                              printed_code: env.printed_code,
                              tier: 1,
                              outcome: "match",
                              party_id: partyFor(actor),
                            })
                          }
                        >
                          T1 match
                        </button>
                        <button
                          type="button"
                          className={btnMuted}
                          onClick={() =>
                            run("RecordSignatureReview", {
                              printed_code: env.printed_code,
                              tier: 1,
                              outcome: "mismatch",
                              party_id: partyFor(actor),
                            })
                          }
                        >
                          T1 mismatch
                        </button>
                        <button
                          type="button"
                          className={btnMuted}
                          onClick={() =>
                            run("RecordSignatureReview", {
                              printed_code: env.printed_code,
                              tier: 1,
                              outcome: "unsigned",
                              party_id: partyFor(actor),
                            })
                          }
                        >
                          unsigned
                        </button>
                      </>
                    )}
                    {env.status === "needs_tier2" && (
                      <>
                        <button
                          type="button"
                          className={btn}
                          onClick={() =>
                            run("RecordSignatureReview", {
                              printed_code: env.printed_code,
                              tier: 2,
                              outcome: "match",
                              party_id: partyFor(actor),
                            })
                          }
                        >
                          T2 match
                        </button>
                        <button
                          type="button"
                          className={btnMuted}
                          onClick={() =>
                            run("RecordSignatureReview", {
                              printed_code: env.printed_code,
                              tier: 2,
                              outcome: "mismatch",
                              party_id: partyFor(actor),
                            })
                          }
                        >
                          T2 mismatch
                        </button>
                      </>
                    )}
                    {env.status === "challenged" && (
                      <button
                        type="button"
                        className={btn}
                        onClick={() => run("RecordCureNotice", { printed_code: env.printed_code })}
                      >
                        Send cure notice
                      </button>
                    )}
                    {env.status === "notice_sent" && (
                      <button
                        type="button"
                        className={btn}
                        onClick={() => run("RecordCureReceived", { printed_code: env.printed_code })}
                      >
                        Cure received
                      </button>
                    )}
                    {env.status === "cure_received" && (
                      <button
                        type="button"
                        className={btn}
                        onClick={() =>
                          run("AcceptMailEnvelope", {
                            printed_code: env.printed_code,
                            party_id: partyFor(actor),
                          })
                        }
                      >
                        Accept after cure
                      </button>
                    )}
                    {env.status === "accepted" && (
                      <button
                        type="button"
                        className={btn}
                        onClick={() => run("RecordMailCounted", { printed_code: env.printed_code })}
                      >
                        Count
                      </button>
                    )}
                    <button
                      type="button"
                      className={btnMuted}
                      onClick={() =>
                        run("RecordVoterContact", {
                          printed_code: env.printed_code,
                          note: "contact voter about envelope",
                        })
                      }
                    >
                      Contact voter
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2 className="text-lg font-medium">Ballot interpretation</h2>
      <p className="text-sm text-slate-400">
        Oriented camera PNG, square up / circle down. Each person chooses marks.
        Interpretations stay independent. Contacting the voter is a logged fact, not OCR.
      </p>
      {sheets.length === 0 && (
        <p className="text-sm text-slate-500">No committed sheets yet. Dual-scan still stores a review face.</p>
      )}
      <div className="grid gap-4">
        {sheets.map((sheet) => (
          <BallotCard key={sheet.printed_code} sheet={sheet} actor={actor} run={run} />
        ))}
      </div>
      <h2 className="text-lg font-medium">Write-in cure</h2>
      <p className="text-sm text-slate-400">
        Occupied write-in oval crops. Humans type the name. Autocomplete is previously
        typed names, not handwriting OCR. Two people; split is disagreement.
      </p>
      {writeins.length === 0 && (
        <p className="text-sm text-slate-500">No write-in crops yet.</p>
      )}
      <div className="grid gap-4">
        {writeins.map((row) => (
          <WriteInCureCard
            key={row.crop_id}
            row={row}
            actor={actor}
            catalog={typedNames}
            run={run}
          />
        ))}
      </div>
      <h2 className="text-lg font-medium">Uncountable sheets</h2>
      <p className="text-sm text-slate-400">
        Counters that cannot commit occupancy land here as <code>counter_disagreement</code>.
        Torn or damaged stock is a clerk label. Cameras still succeed.
      </p>
      <form
        className="grid gap-3 rounded-xl border border-slate-800 p-4 md:grid-cols-3"
        onSubmit={async (ev) => {
          ev.preventDefault();
          const form = ev.target;
          await run("RecordUncountableSheet", {
            printed_code: form.printed_code.value.trim(),
            reason: form.reason.value,
          });
          form.reset();
        }}
      >
        <label className="text-sm">
          Sheet U
          <input name="printed_code" className={`${inp} mt-1`} />
        </label>
        <label className="text-sm">
          Reason
          <select name="reason" className={`${inp} mt-1`} defaultValue="torn">
            <option value="torn">torn</option>
            <option value="damaged">damaged</option>
            <option value="blank_unprocessable">blank unprocessable</option>
            <option value="counter_disagreement">counter disagreement</option>
          </select>
        </label>
        <div className="flex items-end">
          <button type="submit" className={btnMuted}>
            Record uncountable
          </button>
        </div>
      </form>
      <ul className="space-y-1 text-sm text-slate-300">
        {uncountable.length === 0 && counterUncountable.length === 0 && (
          <li className="text-slate-500">None yet. A counter split also lands here.</li>
        )}
        {uncountable.map((row) => (
          <li key={`cap-${row.printed_code}-${row.reason}`}>
            <span className="font-mono">{row.printed_code}</span> · {row.reason}
          </li>
        ))}
        {counterUncountable.map((row) => (
          <li key={`cnt-${row.printed_code}-${row.image_set_id}`}>
            <span className="font-mono">{row.printed_code}</span> · {row.reason}
          </li>
        ))}
      </ul>
    </OfficialShell>
  );
}

function BallotCard({ sheet, actor, run }) {
  const options = sheet.options || [];
  const fills = sheet.fills || {};
  const [threshold, setThreshold] = useState(Number(sheet.mark_fill_threshold || 0.1));
  const [picks, setPicks] = useState(() =>
    Object.keys(fills).length
      ? marksFromFills(fills, Number(sheet.mark_fill_threshold || 0.1))
      : Object.fromEntries(options.map((o) => [o.option_id, "no_mark"])),
  );
  const sha = sheet.oriented_png_sha256;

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
        <p className="mb-2 font-mono text-sm">{sheet.printed_code}</p>
        {sha ? (
          <img
            src={`/objects/${sha}`}
            alt={`oriented ballot ${sheet.printed_code}`}
            className="max-h-[28rem] w-auto rounded-md bg-white"
          />
        ) : (
          <p className="text-sm text-slate-500">No oriented PNG yet.</p>
        )}
      </div>
      <div className="space-y-3">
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
          <button
            type="button"
            className={btnMuted}
            onClick={() =>
              run("RecordVoterContact", {
                printed_code: sheet.printed_code,
                note: "contact voter about this sheet",
              })
            }
          >
            Contact voter
          </button>
        </div>
        <ul className="text-xs text-slate-400">
          {(sheet.interpretations || []).map((row) => (
            <li key={row.actor_key_id}>
              {row.actor_key_id} ({row.party_id}):{" "}
              {(row.marks || []).map((m) => `${m.option_id}=${m.state}`).join(", ")}
            </li>
          ))}
          {(sheet.contacts || []).map((c, i) => (
            <li key={`${c.actor_key_id}-${i}`}>contact · {c.actor_key_id} · {c.note}</li>
          ))}
        </ul>
      </div>
    </article>
  );
}

function WriteInCureCard({ row, actor, catalog, run }) {
  const [typed, setTyped] = useState("");
  const hints = useMemo(() => suggestTypedNames(typed, catalog), [typed, catalog]);

  return (
    <article className="grid gap-3 rounded-xl border border-slate-800 p-4 md:grid-cols-2">
      <div>
        <p className="mb-2 font-mono text-sm">
          {row.ballot_id} · {row.contest_id} · {row.status}
        </p>
        <img
          src={`/writein-crops/${row.crop_id}`}
          alt={`write-in crop ${row.crop_id}`}
          className="max-h-40 w-auto rounded-md bg-white"
        />
      </div>
      <div className="space-y-2">
        <label className="block text-sm">
          Typed name
          <input
            className={`${inp} mt-1`}
            list={`writein-hints-${row.crop_id}`}
            value={typed}
            onChange={(ev) => setTyped(ev.target.value)}
            placeholder="Pat Lee"
          />
        </label>
        <datalist id={`writein-hints-${row.crop_id}`}>
          {hints.map((n) => (
            <option key={n} value={n} />
          ))}
        </datalist>
        {hints.length > 0 && (
          <ul className="flex flex-wrap gap-1 text-xs">
            {hints.map((n) => (
              <li key={n}>
                <button type="button" className={btnMuted} onClick={() => setTyped(n)}>
                  {n}
                </button>
              </li>
            ))}
          </ul>
        )}
        <button
          type="button"
          className={btn}
          onClick={() =>
            run("RecordWriteInCure", {
              crop_id: row.crop_id,
              typed_name: typed,
              party_id: partyFor(actor),
            })
          }
        >
          Record write-in
        </button>
        <ul className="text-xs text-slate-400">
          {(row.interpretations || []).map((r) => (
            <li key={r.actor_key_id}>
              {r.actor_key_id} ({r.party_id}): {r.typed_name}
            </li>
          ))}
        </ul>
      </div>
    </article>
  );
}

function partyFor(actor) {
  const a = String(actor || "");
  if (a.includes("party-b") || a.includes("REP")) return "REP";
  if (a.includes("party-a") || a.includes("DEM")) return "DEM";
  return "DEM";
}
