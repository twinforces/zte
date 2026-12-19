import { useCallback, useEffect, useState } from "react";
import { labChrome } from "./labChrome.js";
import { getQuery, postCommand } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { VOTE_VARIATIONS } from "./vriForm.js";
import { groupContests } from "./groupContests.js";

export default function CreateDesk({ actor, setActor, log, note }) {
  const [contestName, setContestName] = useState("Mayor");
  const [contestKind, setContestKind] = useState("candidate_office");
  const [contestWriteIn, setContestWriteIn] = useState(false);
  const [contestBreakBefore, setContestBreakBefore] = useState(false);
  const [contestKeepTogether, setContestKeepTogether] = useState(true);
  const [contestGroup, setContestGroup] = useState("");
  const [contestDividerAfter, setContestDividerAfter] = useState(false);
  const [voteFor, setVoteFor] = useState(1);
  const [voteVariation, setVoteVariation] = useState("n-of-m");
  const [numberElected, setNumberElected] = useState(1);
  const [numberRunoff, setNumberRunoff] = useState("");
  const [hasRotation, setHasRotation] = useState(false);
  const [electionDistrictId, setElectionDistrictId] = useState("");
  const [sequenceOrder, setSequenceOrder] = useState("");
  const [otherVoteVariation, setOtherVoteVariation] = useState("");
  const [optionStatus, setOptionStatus] = useState("qualified");
  const [optionContestId, setOptionContestId] = useState("");
  const [optionName, setOptionName] = useState("");
  const [optionParty, setOptionParty] = useState("");
  const [optionSeq, setOptionSeq] = useState("🦊,💀");
  const [contests, setContests] = useState([]);
  const [parties, setParties] = useState([]);
  const [partyAbbr, setPartyAbbr] = useState("");
  const [partyName, setPartyName] = useState("");
  const [primaryParty, setPrimaryParty] = useState("");
  const [ballotPrecinct, setBallotPrecinct] = useState("p1");
  const [unitType, setUnitType] = useState("precinct");
  const [unitName, setUnitName] = useState("");
  const [units, setUnits] = useState([]);
  const [draftParties, setDraftParties] = useState([]);
  const [draftUnits, setDraftUnits] = useState([]);
  const [draftContests, setDraftContests] = useState([]);
  const [draftOptions, setDraftOptions] = useState([]);
  const [draftAssignments, setDraftAssignments] = useState([]);

  const refreshContests = useCallback(async () => {
    try {
      const body = await getQuery("ListContests", {}, actor);
      setContests(body.contests || []);
    } catch (e) {
      note(e.message);
    }
  }, [actor, note]);

  const refreshParties = useCallback(async () => {
    try {
      const body = await getQuery("ListParties", {}, actor);
      setParties((body.parties || []).filter((p) => p.valid !== false));
    } catch (e) {
      note(e.message);
    }
  }, [actor, note]);

  const refreshUnits = useCallback(async () => {
    try {
      const body = await getQuery("ListReportingUnits", {}, actor);
      setUnits((body.items || []).filter((u) => u.valid !== false));
    } catch (e) {
      note(e.message);
    }
  }, [actor, note]);

  useEffect(() => {
    refreshContests();
    refreshParties();
    refreshUnits();
  }, [refreshContests, refreshParties, refreshUnits]);

  async function onDefineContest(ev) {
    ev.preventDefault();
    const key = crypto.randomUUID();
    setDraftContests((d) => [
      ...d,
      {
        key,
        stylePrecincts: [],
        body: {
          name: contestName.trim() || undefined,
          kind: contestKind,
          vote_for: Number(voteFor) || 1,
          VotesAllowed: Number(voteFor) || 1,
          VoteVariation: voteVariation,
          NumberElected: Number(numberElected) || 1,
          NumberRunoff: numberRunoff === "" ? undefined : Number(numberRunoff),
          HasRotation: hasRotation,
          ElectionDistrictId: electionDistrictId || undefined,
          SequenceOrder: sequenceOrder === "" ? undefined : Number(sequenceOrder),
          OtherVoteVariation: voteVariation === "other" ? otherVoteVariation : undefined,
          write_in: contestWriteIn,
          break_before: contestBreakBefore,
          keep_together: contestKeepTogether,
          group: contestGroup || undefined,
          divider_after: contestDividerAfter,
          PrimaryPartyIds: primaryParty ? [primaryParty] : undefined,
        },
      },
    ]);
    setOptionContestId(`draft:${key}`);
    note("queued contest (not on the ledger until Submit)");
  }

  async function onDefineOption(ev) {
    ev.preventDefault();
    const sequence = optionSeq
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const body = {
      contest_id: optionContestId.startsWith("draft:") ? undefined : optionContestId,
      name: optionName.trim() || undefined,
      party_id: optionParty || undefined,
      sequence,
      CandidatePreElectionStatus: optionStatus,
    };
    setDraftOptions((d) => [
      ...d,
      {
        draftContestKey: optionContestId.startsWith("draft:")
          ? optionContestId.slice(6)
          : null,
        body,
      },
    ]);
    note("queued option (not on the ledger until Submit)");
  }

  async function onDefineParty(ev) {
    ev.preventDefault();
    setDraftParties((d) => [
      ...d,
      { abbreviation: partyAbbr.trim(), name: partyName.trim() },
    ]);
    setPartyAbbr("");
    setPartyName("");
    note("queued party (not on the ledger until Submit)");
  }

  async function onDefineUnit(ev) {
    ev.preventDefault();
    setDraftUnits((d) => [...d, { Type: unitType, name: unitName.trim() }]);
    setUnitName("");
    note("queued reporting unit (not on the ledger until Submit)");
  }

  async function onAssignStyle(contestId) {
    if (contestId.startsWith("draft:")) {
      const key = contestId.slice(6);
      setDraftContests((d) =>
        d.map((c) =>
          c.key === key
            ? {
                ...c,
                stylePrecincts: [
                  ...new Set([...(c.stylePrecincts || []), ballotPrecinct]),
                ],
              }
            : c
        )
      );
      note(`queued ${ballotPrecinct} on draft contest`);
      return;
    }
    setDraftAssignments((d) => [
      ...d,
      {
        precinct_id: ballotPrecinct,
        contest_id: contestId,
        break_before: contestBreakBefore,
        keep_together: contestKeepTogether,
        group: contestGroup || undefined,
        divider_after: contestDividerAfter,
      },
    ]);
    note(`queued style ${ballotPrecinct} (not on the ledger until Submit)`);
  }

  const draftCount =
    draftParties.length +
    draftUnits.length +
    draftContests.length +
    draftOptions.length +
    draftAssignments.length;

  async function onSubmitDefinition() {
    const items = [
      ...draftParties.map((body) => ({ command: "DefineParty", body })),
      ...draftUnits.map((body) => ({ command: "DefineReportingUnit", body })),
      ...draftContests.map((c) => ({
        command: "DefineContest",
        body: {
          ...c.body,
          options: draftOptions
            .filter((o) => o.draftContestKey === c.key)
            .map((o) => o.body),
          style_precincts: c.stylePrecincts || [],
        },
      })),
      ...draftOptions
        .filter((o) => !o.draftContestKey)
        .map((o) => ({ command: "DefineOption", body: o.body })),
      ...draftAssignments.map((body) => ({ command: "AssignStyleContest", body })),
    ];
    try {
      const r = await postCommand("SubmitElectionDefinition", actor, { items });
      note(`submit ${r.status} ${r.item_count} objects`);
      setDraftParties([]);
      setDraftUnits([]);
      setDraftContests([]);
      setDraftOptions([]);
      setDraftAssignments([]);
      await refreshContests();
      await refreshParties();
      await refreshUnits();
    } catch (e) {
      note(e.message);
    }
  }

  return (
    <OfficialShell desk="create" title="Election definition" actor={actor} setActor={setActor} log={log}>
      {labChrome() && (
        <p className="text-sm text-slate-400">
          Contests, candidates, measures, precinct styles. Government seat only. Not the voter roll.
          Queue objects, then Submit once. Closing the laptop after Submit is fine; successive posts are not.
        </p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          disabled={draftCount === 0}
          onClick={onSubmitDefinition}
          className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white disabled:bg-slate-700"
        >
          Submit definition{draftCount ? ` (${draftCount})` : ""}
        </button>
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
        <div className="space-y-2 text-sm">
          {draftCount > 0 && (
            <div className="rounded-xl border border-amber-700 bg-slate-900 p-3 text-amber-200">
              <p className="font-medium">Uncommitted draft</p>
              <ul className="mt-1 space-y-1 text-sm">
                {draftParties.map((p, i) => (
                  <li key={`p-${i}`}>party {p.abbreviation}</li>
                ))}
                {draftUnits.map((u, i) => (
                  <li key={`u-${i}`}>
                    unit {u.Type} {u.name}
                  </li>
                ))}
                {draftContests.map((c) => (
                  <li key={c.key}>
                    contest {c.body.name || c.body.kind}
                    {c.stylePrecincts?.length ? ` → ${c.stylePrecincts.join(", ")}` : ""}
                    <button
                      type="button"
                      className="ml-2 text-xs text-emerald-400"
                      onClick={() => setOptionContestId(`draft:${c.key}`)}
                    >
                      add options
                    </button>
                    <button
                      type="button"
                      className="ml-2 text-xs text-emerald-400"
                      onClick={() => onAssignStyle(`draft:${c.key}`)}
                    >
                      Put on {ballotPrecinct}
                    </button>
                  </li>
                ))}
                {draftOptions.map((o, i) => (
                  <li key={`o-${i}`}>option {o.body.name || "(clone)"}</li>
                ))}
                {draftAssignments.map((a, i) => (
                  <li key={`a-${i}`}>
                    style {a.precinct_id} {a.contest_id}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {contests.length === 0 && draftContests.length === 0 && (
            <p className="text-slate-500">No accepted contests</p>
          )}
          {groupContests(contests).map((loc) => {
            const showParty = loc.parties.length > 1 || loc.parties[0].party !== "all";
            const open = loc.count <= 8 && !loc.location.startsWith("Precinct committee");
            return (
              <details
                key={loc.location}
                className="rounded-xl border border-slate-800 bg-slate-900 p-3"
                defaultOpen={open}
              >
                <summary className="cursor-pointer font-medium text-slate-200">
                  {loc.location}{" "}
                  <span className="font-normal text-slate-500">({loc.count})</span>
                </summary>
                {loc.parties.map((party) => (
                  <div key={party.party} className="mt-2">
                    {showParty && (
                      <h3 className="text-xs uppercase tracking-wide text-emerald-500">
                        {party.label}
                      </h3>
                    )}
                    <ul className="space-y-2">
                      {party.contests.map((c) => (
                        <li key={c.id} className="rounded-lg border border-slate-800 p-3">
                          <button
                            type="button"
                            className="text-left"
                            onClick={() => setOptionContestId(c.id)}
                          >
                            <span className={c.valid ? "" : "text-slate-500 line-through"}>
                              {c.kind} · {c.name}
                              {c.VoteVariation ? ` · ${c.VoteVariation}` : ""}
                              {c.vote_for ? ` · vote for ${c.vote_for}` : ""}
                              {c.write_in ? " · write-in" : ""}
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
                                {o.name}
                                {o.party_id ? ` · ${o.party_id}` : ""} {(o.sequence || []).join(" ")}
                              </li>
                            ))}
                          </ul>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </details>
            );
          })}
        </div>
        <div className="grid gap-4">
          <form onSubmit={onDefineParty} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
            <h2 className="text-lg font-medium">Party catalog</h2>
            <p className="text-sm text-slate-400">
              This election&apos;s qualified parties. Not a builtin Democrat / Republican list.
            </p>
            <ul className="text-sm text-slate-300">
              {parties.length === 0 && <li className="text-slate-500">No parties yet</li>}
              {parties.map((p) => (
                <li key={p.id}>
                  {p.abbreviation} · {p.name}
                </li>
              ))}
            </ul>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="abbreviation (party id on options)"
              value={partyAbbr}
              onChange={(e) => setPartyAbbr(e.target.value)}
              required
            />
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="party name"
              value={partyName}
              onChange={(e) => setPartyName(e.target.value)}
              required
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Queue party
            </button>
          </form>
          <form onSubmit={onDefineUnit} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
            <h2 className="text-lg font-medium">Reporting units</h2>
            <p className="text-sm text-slate-400">
              NIST geography for this election. Precincts, districts, drop boxes. Not a GIS novel.
            </p>
            <ul className="text-sm text-slate-300">
              {units.length === 0 && <li className="text-slate-500">No units yet</li>}
              {units.map((u) => (
                <li key={u.id}>
                  {u.Type} · {u.Name?.Text?.[0]?.Value || u.Name || u.Number || u.id}
                </li>
              ))}
            </ul>
            <select
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              value={unitType}
              onChange={(e) => setUnitType(e.target.value)}
            >
              <option value="precinct">precinct</option>
              <option value="county">county</option>
              <option value="city">city</option>
              <option value="town">town</option>
              <option value="ward">ward</option>
              <option value="drop-box">drop-box</option>
              <option value="polling-place">polling-place</option>
              <option value="congressional">congressional</option>
              <option value="state-house">state-house</option>
              <option value="state-senate">state-senate</option>
              <option value="school">school</option>
              <option value="other">other</option>
            </select>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="unit name or number"
              value={unitName}
              onChange={(e) => setUnitName(e.target.value)}
              required
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Queue unit
            </button>
          </form>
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
              <option value="retention">retention</option>
              <option value="party">party</option>
              <option value="straight_party">straight party</option>
              <option value="party_preference">party preference</option>
              <option value="activation">activation</option>
            </select>
            <select
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              value={voteVariation}
              onChange={(e) => setVoteVariation(e.target.value)}
            >
              {VOTE_VARIATIONS.map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
            {voteVariation === "other" && (
              <input
                className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                placeholder="other vote variation"
                value={otherVoteVariation}
                onChange={(e) => setOtherVoteVariation(e.target.value)}
              />
            )}
            <div className="grid grid-cols-2 gap-2">
              <input
                className="rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                type="number"
                min="1"
                placeholder="votes allowed"
                value={voteFor}
                onChange={(e) => setVoteFor(e.target.value)}
              />
              <input
                className="rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                type="number"
                min="1"
                placeholder="number elected"
                value={numberElected}
                onChange={(e) => setNumberElected(e.target.value)}
              />
              <input
                className="rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                type="number"
                min="0"
                placeholder="number runoff"
                value={numberRunoff}
                onChange={(e) => setNumberRunoff(e.target.value)}
              />
              <input
                className="rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
                type="number"
                min="0"
                placeholder="sequence order"
                value={sequenceOrder}
                onChange={(e) => setSequenceOrder(e.target.value)}
              />
            </div>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="election district id"
              value={electionDistrictId}
              onChange={(e) => setElectionDistrictId(e.target.value)}
            />
            <select
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              value={primaryParty}
              onChange={(e) => setPrimaryParty(e.target.value)}
            >
              <option value="">open primary / no party filter</option>
              {parties.map((p) => (
                <option key={p.id} value={p.abbreviation}>
                  closed primary · {p.abbreviation} · {p.name}
                </option>
              ))}
              {draftParties.map((p, i) => (
                <option key={`draft-${i}`} value={p.abbreviation}>
                  draft · {p.abbreviation} · {p.name}
                </option>
              ))}
            </select>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={hasRotation}
                onChange={(e) => setHasRotation(e.target.checked)}
              />
              Has rotation
            </label>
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
              Queue contest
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
            <select
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              value={optionParty}
              onChange={(e) => setOptionParty(e.target.value)}
            >
              <option value="">no party / measure</option>
              {parties.map((p) => (
                <option key={p.id} value={p.abbreviation}>
                  {p.abbreviation} · {p.name}
                </option>
              ))}
              {draftParties.map((p, i) => (
                <option key={`draft-opt-${i}`} value={p.abbreviation}>
                  draft · {p.abbreviation} · {p.name}
                </option>
              ))}
            </select>
            <input
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              placeholder="emoji sequence party,candidate"
              value={optionSeq}
              onChange={(e) => setOptionSeq(e.target.value)}
            />
            <select
              className="w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700"
              value={optionStatus}
              onChange={(e) => setOptionStatus(e.target.value)}
            >
              <option value="filed">filed</option>
              <option value="qualified">qualified</option>
              <option value="withdrawn">withdrawn</option>
            </select>
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Queue option
            </button>
          </form>
        </div>
      </div>
    </OfficialShell>
  );
}
