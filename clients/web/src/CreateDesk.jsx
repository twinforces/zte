import { useCallback, useEffect, useState } from "react";
import { labChrome } from "./labChrome.js";
import { getQuery, postCommand } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";

export default function CreateDesk({ actor, setActor, log, note }) {
  const [contestName, setContestName] = useState("Mayor");
  const [contestKind, setContestKind] = useState("candidate_office");
  const [contestWriteIn, setContestWriteIn] = useState(false);
  const [contestBreakBefore, setContestBreakBefore] = useState(false);
  const [contestKeepTogether, setContestKeepTogether] = useState(true);
  const [contestGroup, setContestGroup] = useState("");
  const [contestDividerAfter, setContestDividerAfter] = useState(false);
  const [optionContestId, setOptionContestId] = useState("");
  const [optionName, setOptionName] = useState("");
  const [optionParty, setOptionParty] = useState("a");
  const [optionSeq, setOptionSeq] = useState("🦊,💀");
  const [contests, setContests] = useState([]);
  const [ballotPrecinct, setBallotPrecinct] = useState("p1");

  const refreshContests = useCallback(async () => {
    try {
      const body = await getQuery("ListContests", {}, actor);
      setContests(body.contests || []);
    } catch (e) {
      note(e.message);
    }
  }, [actor, note]);

  useEffect(() => {
    refreshContests();
  }, [refreshContests]);

  async function onDefineContest(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("DefineContest", actor, {
        name: contestName.trim() || undefined,
        kind: contestKind,
        vote_for: 1,
        write_in: contestWriteIn,
        break_before: contestBreakBefore,
        keep_together: contestKeepTogether,
        group: contestGroup || undefined,
        divider_after: contestDividerAfter,
      });
      note(`contest ${r.status} ${r.contest_id}`);
      await refreshContests();
    } catch (e) {
      note(e.message);
    }
  }

  async function onDefineOption(ev) {
    ev.preventDefault();
    try {
      const sequence = optionSeq
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const r = await postCommand("DefineOption", actor, {
        contest_id: optionContestId,
        name: optionName.trim() || undefined,
        party_id: optionParty,
        sequence,
      });
      note(`option ${r.status} ${r.name || r.option_id}`);
      await refreshContests();
    } catch (e) {
      note(e.message);
    }
  }

  async function onAssignStyle(contestId) {
    try {
      const r = await postCommand("AssignStyleContest", actor, {
        precinct_id: ballotPrecinct,
        contest_id: contestId,
        break_before: contestBreakBefore,
        keep_together: contestKeepTogether,
        group: contestGroup || undefined,
        divider_after: contestDividerAfter,
      });
      note(`style ${r.status} ${ballotPrecinct} ${r.assignment_id}`);
    } catch (e) {
      note(e.message);
    }
  }

  return (
    <OfficialShell desk="create" title="Election definition" actor={actor} setActor={setActor} log={log}>
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Contests, candidates, measures, precinct styles. Government seat only. Not the voter roll.
        </p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <label className="text-sm text-slate-300">
          Precinct style
          <input
            className="ml-2 w-28 rounded-md bg-slate-950 px-2 py-1 text-sm ring-1 ring-slate-700"
            value={ballotPrecinct}
            onChange={(e) => setBallotPrecinct(e.target.value)}
          />
        </label>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <ul className="space-y-2 text-sm">
          {contests.length === 0 && <li className="text-slate-500">No accepted contests</li>}
          {contests.map((c) => (
            <li key={c.id} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <button type="button" className="text-left" onClick={() => setOptionContestId(c.id)}>
                <span className={c.valid ? "" : "text-slate-500 line-through"}>
                  {c.kind} · {c.name}
                  {c.write_in ? " · write-in" : ""}
                  {c.group ? ` · ${c.group}` : ""}
                </span>
                <span className="block font-mono text-xs text-slate-500">{c.id}</span>
              </button>
              {c.valid && (
                <button
                  type="button"
                  className="mt-2 text-xs text-emerald-400"
                  onClick={() => onAssignStyle(c.id)}
                >
                  Put on {ballotPrecinct}
                </button>
              )}
              <ul className="mt-2 text-slate-300">
                {(c.options || []).map((o) => (
                  <li key={o.id}>
                    {o.name} {(o.sequence || []).join(" ")}
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
        <div className="grid gap-4">
          <form onSubmit={onDefineContest} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
            <h2 className="text-lg font-medium">Add contest</h2>
            <div className="flex gap-2">
              <input
                className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                placeholder={
                  contestKind === "candidate_office"
                    ? "contest name"
                    : "measure title, or blank for a poem line"
                }
                value={contestName}
                onChange={(e) => setContestName(e.target.value)}
              />
              {contestKind !== "candidate_office" && (
                <button
                  type="button"
                  className="shrink-0 rounded-md bg-slate-800 px-3 py-2 text-xs text-slate-200"
                  onClick={async () => {
                    try {
                      const body = await getQuery("NextMeasureLine", {}, actor);
                      setContestName(body.name);
                    } catch (e) {
                      note(e.message);
                    }
                  }}
                >
                  Poem line
                </button>
              )}
            </div>
            <select
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              value={contestKind}
              onChange={(e) => setContestKind(e.target.value)}
            >
              <option value="candidate_office">candidate office</option>
              <option value="initiative">initiative</option>
              <option value="proposition">proposition</option>
            </select>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="group label (optional)"
              value={contestGroup}
              onChange={(e) => setContestGroup(e.target.value)}
            />
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={contestWriteIn}
                onChange={(e) => setContestWriteIn(e.target.checked)}
              />
              Allow write-in
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={contestBreakBefore}
                onChange={(e) => setContestBreakBefore(e.target.checked)}
              />
              Start on a new sheet
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={contestKeepTogether}
                onChange={(e) => setContestKeepTogether(e.target.checked)}
              />
              Keep contest together
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={contestDividerAfter}
                onChange={(e) => setContestDividerAfter(e.target.checked)}
              />
              Divider after
            </label>
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Add contest
            </button>
          </form>
          <form onSubmit={onDefineOption} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
            <h2 className="text-lg font-medium">Add option</h2>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="contest id"
              value={optionContestId}
              onChange={(e) => setOptionContestId(e.target.value)}
            />
            <div className="flex gap-2">
              <input
                className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                placeholder="option name, or blank for a clone name"
                value={optionName}
                onChange={(e) => setOptionName(e.target.value)}
              />
              <button
                type="button"
                className="shrink-0 rounded-md bg-slate-800 px-3 py-2 text-xs text-slate-200"
                onClick={async () => {
                  try {
                    const body = await getQuery("NextCloneName", {}, actor);
                    setOptionName(body.name);
                  } catch (e) {
                    note(e.message);
                  }
                }}
              >
                Clone name
              </button>
            </div>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="party id"
              value={optionParty}
              onChange={(e) => setOptionParty(e.target.value)}
            />
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="emoji sequence party,candidate"
              value={optionSeq}
              onChange={(e) => setOptionSeq(e.target.value)}
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Add option
            </button>
          </form>
        </div>
      </div>
    </OfficialShell>
  );
}
