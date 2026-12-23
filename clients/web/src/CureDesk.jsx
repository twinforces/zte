import { labChrome } from "./labChrome.js";
import { postCommand, SEATS } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { useQuery } from "grumpy-react";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";
const btn = "rounded-md bg-emerald-700 px-3 py-1.5 text-sm text-white";
const btnMuted = "rounded-md bg-slate-800 px-3 py-1.5 text-sm text-slate-100 ring-1 ring-slate-600";

export default function CureDesk({ actor, setActor, log, note }) {
  const q = useQuery("MailEnvelopeQueue", {}, actor);
  const uncountableQ = useQuery("UncountableSheets", {}, actor);
  const policy = q.data?.cure_policy || {};
  const envelopes = q.data?.envelopes || [];
  const uncountable = uncountableQ.data?.sheets || [];

  async function run(name, body) {
    try {
      const r = await postCommand(name, actor, body);
      note(`${name} → ${r.status || "ok"}`);
      await q.refetch();
      await uncountableQ.refetch();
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
          Images here are PLACEHOLDER labels; this desk does not OCR handwriting.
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
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2 className="text-lg font-medium">Uncountable sheets</h2>
      <p className="text-sm text-slate-400">
        Cameras will not read 100%. Dual-scan mismatch, unreadable QR, torn or damaged
        stock is an inventory bucket, not a silent miss. Overvotes in an oval still count
        as occupancy bits; this list is whole sheets the scanners would not commit.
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
            <option value="unreadable">unreadable</option>
            <option value="blank_unprocessable">blank unprocessable</option>
            <option value="dual_scan_mismatch">dual-scan mismatch</option>
          </select>
        </label>
        <div className="flex items-end">
          <button type="submit" className={btnMuted}>
            Record uncountable
          </button>
        </div>
      </form>
      <ul className="space-y-1 text-sm text-slate-300">
        {uncountable.length === 0 && (
          <li className="text-slate-500">None yet. A camera mismatch also lands here.</li>
        )}
        {uncountable.map((row) => (
          <li key={`${row.printed_code}-${row.reason}`}>
            <span className="font-mono">{row.printed_code}</span> · {row.reason}
          </li>
        ))}
      </ul>
    </OfficialShell>
  );
}

function partyFor(actor) {
  const a = String(actor || "");
  if (a.includes("party-b") || a.includes("REP")) return "REP";
  if (a.includes("party-a") || a.includes("DEM")) return "DEM";
  return "DEM";
}
