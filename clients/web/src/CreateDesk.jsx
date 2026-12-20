import { useState } from "react";
import { labChrome } from "./labChrome.js";
import { getQuery, postCommand } from "./officialApi.js";
import OfficialShell from "./OfficialShell.jsx";
import { groupContests } from "./groupContests.js";
import { useQueries, pickKeyPaths } from "grumpy-react";
import { DataTable, KvcField, RelationPopup } from "grumpy-react/ui";
import { MODELS } from "./kvc/clerkModels.js";

const UNIT_PATHS = [
  "Type",
  {
    key: "name",
    path: "Name.Text.@0.Value",
    title: "name",
    fallback: (u) => u.name || u.Number || u.id,
  },
];
const PARTY_PATHS = ["abbreviation", "name"];
const CONTEST_PATHS = [
  "kind",
  {
    key: "name",
    path: "name",
    title: "name",
    fallback: (c) => c.name || c.kind,
  },
  "id",
];

function emptyContest() {
  return {
    name: "Mayor",
    kind: "candidate_office",
    write_in: false,
    break_before: false,
    keep_together: true,
    group: "",
    divider_after: false,
    vote_for: 1,
    VoteVariation: "n-of-m",
    NumberElected: 1,
    NumberRunoff: null,
    HasRotation: false,
    ElectionDistrictId: "",
    SequenceOrder: null,
    OtherVoteVariation: "",
    PrimaryPartyIds: "",
  };
}

function emptyOption() {
  return {
    contest_id: "",
    name: "",
    party_id: "",
    sequence: "🦊,💀",
    CandidatePreElectionStatus: "qualified",
  };
}

export default function CreateDesk({ actor, setActor, log, note }) {
  const [contestModel, setContestModel] = useState(emptyContest);
  const [optionModel, setOptionModel] = useState(emptyOption);
  const [partyModel, setPartyModel] = useState({ abbreviation: "", name: "" });
  const [unitModel, setUnitModel] = useState({ Type: "precinct", name: "" });
  const [styleModel, setStyleModel] = useState({ precinct_id: "" });
  const catalog = useQueries(
    [
      { name: "ListContests" },
      { name: "ListParties" },
      { name: "ListReportingUnits" },
    ],
    actor,
  );
  const contestsQ = {
    loading: catalog.loading,
    error: catalog.error,
    data: catalog.data.ListContests,
    refetch: catalog.refetch,
  };
  const partiesQ = { loading: catalog.loading, data: catalog.data.ListParties };
  const unitsQ = { loading: catalog.loading, data: catalog.data.ListReportingUnits };
  const contests = contestsQ.data?.contests || [];
  const parties = (partiesQ.data?.parties || []).filter((p) => p.valid !== false);
  const units = (unitsQ.data?.items || []).filter((u) => u.valid !== false);
  const [draftParties, setDraftParties] = useState([]);
  const [draftUnits, setDraftUnits] = useState([]);
  const [draftContests, setDraftContests] = useState([]);
  const [draftOptions, setDraftOptions] = useState([]);
  const [draftAssignments, setDraftAssignments] = useState([]);

  function refreshCatalog() {
    contestsQ.refetch();
    partiesQ.refetch();
    unitsQ.refetch();
  }

  async function onDefineContest(ev) {
    ev.preventDefault();
    const key = crypto.randomUUID();
    const voteFor = Number(contestModel.vote_for) || 1;
    setDraftContests((d) => [
      ...d,
      {
        key,
        stylePrecincts: [],
        body: {
          name: (contestModel.name || "").trim() || undefined,
          kind: contestModel.kind,
          vote_for: voteFor,
          VotesAllowed: voteFor,
          VoteVariation: contestModel.VoteVariation,
          NumberElected: Number(contestModel.NumberElected) || 1,
          NumberRunoff:
            contestModel.NumberRunoff == null || contestModel.NumberRunoff === ""
              ? undefined
              : Number(contestModel.NumberRunoff),
          HasRotation: Boolean(contestModel.HasRotation),
          ElectionDistrictId: contestModel.ElectionDistrictId || undefined,
          SequenceOrder:
            contestModel.SequenceOrder == null || contestModel.SequenceOrder === ""
              ? undefined
              : Number(contestModel.SequenceOrder),
          OtherVoteVariation:
            contestModel.VoteVariation === "other"
              ? contestModel.OtherVoteVariation
              : undefined,
          write_in: Boolean(contestModel.write_in),
          break_before: Boolean(contestModel.break_before),
          keep_together: Boolean(contestModel.keep_together),
          group: contestModel.group || undefined,
          divider_after: Boolean(contestModel.divider_after),
          PrimaryPartyIds: contestModel.PrimaryPartyIds
            ? [contestModel.PrimaryPartyIds]
            : undefined,
        },
      },
    ]);
    setOptionModel((o) => ({ ...o, contest_id: `draft:${key}` }));
    note("queued contest (not on the ledger until Submit)");
  }

  async function onDefineOption(ev) {
    ev.preventDefault();
    const contestId = optionModel.contest_id || "";
    const sequence = String(optionModel.sequence || "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const body = {
      contest_id: contestId.startsWith("draft:") ? undefined : contestId,
      name: (optionModel.name || "").trim() || undefined,
      party_id: optionModel.party_id || undefined,
      sequence,
      CandidatePreElectionStatus: optionModel.CandidatePreElectionStatus,
    };
    setDraftOptions((d) => [
      ...d,
      {
        draftContestKey: contestId.startsWith("draft:") ? contestId.slice(6) : null,
        body,
      },
    ]);
    note("queued option (not on the ledger until Submit)");
  }

  async function onDefineParty(ev) {
    ev.preventDefault();
    setDraftParties((d) => [
      ...d,
      {
        abbreviation: (partyModel.abbreviation || "").trim(),
        name: (partyModel.name || "").trim(),
      },
    ]);
    setPartyModel({ abbreviation: "", name: "" });
    note("queued party (not on the ledger until Submit)");
  }

  async function onDefineUnit(ev) {
    ev.preventDefault();
    setDraftUnits((d) => [
      ...d,
      {
        id: crypto.randomUUID(),
        Type: unitModel.Type,
        name: (unitModel.name || "").trim(),
      },
    ]);
    setUnitModel({ Type: unitModel.Type, name: "" });
    note("queued reporting unit (not on the ledger until Submit)");
  }

  async function onAssignStyle(contestId) {
    const precinctId = styleModel.precinct_id;
    if (contestId.startsWith("draft:")) {
      const key = contestId.slice(6);
      setDraftContests((d) =>
        d.map((c) =>
          c.key === key
            ? {
                ...c,
                stylePrecincts: [
                  ...new Set([...(c.stylePrecincts || []), precinctId]),
                ],
              }
            : c
        )
      );
      note(`queued ${precinctId} on draft contest`);
      return;
    }
    setDraftAssignments((d) => [
      ...d,
      {
        precinct_id: precinctId,
        contest_id: contestId,
        break_before: Boolean(contestModel.break_before),
        keep_together: Boolean(contestModel.keep_together),
        group: contestModel.group || undefined,
        divider_after: Boolean(contestModel.divider_after),
      },
    ]);
    note(`queued style ${precinctId} (not on the ledger until Submit)`);
  }

  const ballotPrecinct = styleModel.precinct_id;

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
      refreshCatalog();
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
        <div className="min-w-[16rem]">
          <RelationPopup
            actor={actor}
            label={MODELS.AssignStyleContest.fields.precinct_id.label}
            field={MODELS.AssignStyleContest.fields.precinct_id}
            requests={[{ name: "ListReportingUnits" }]}
            extractRows={(data) =>
              (data.ListReportingUnits?.items || []).filter((u) => u.valid !== false)
            }
            rows={draftUnits.map((u) => ({
              ...u,
              Name: u.Name || { Text: [{ Value: u.name }] },
            }))}
            keyPaths={UNIT_PATHS}
            fields={MODELS.DefineReportingUnit.fields}
            value={styleModel.precinct_id}
            onChange={(id) => setStyleModel((m) => ({ ...m, precinct_id: id }))}
            pickLabel="Choose precinct"
            empty="No reporting units"
          />
        </div>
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
                      onClick={() =>
                        setOptionModel((o) => ({ ...o, contest_id: `draft:${c.key}` }))
                      }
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
          {contestsQ.loading && <p className="text-slate-500">Loading contests…</p>}
          {contestsQ.error ? (
            <p className="text-amber-400" role="alert">
              {String(contestsQ.error.message || contestsQ.error)}
            </p>
          ) : null}
          {contests.length === 0 && draftContests.length === 0 && !contestsQ.loading && !contestsQ.error && (
            <p className="text-slate-500">No accepted contests</p>
          )}
          {groupContests(contests).map((loc) => {
            const showParty = loc.parties.length > 1 || loc.parties[0].party !== "all";
            const open = loc.count <= 8 && !loc.location.startsWith("Precinct committee");
            return (
              <details
                key={loc.location}
                className="rounded-xl border border-slate-800 bg-slate-900 p-3"
                open={open || undefined}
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
                            onClick={() =>
                              setOptionModel((o) => ({ ...o, contest_id: c.id }))
                            }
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
            <DataTable
              loading={partiesQ.loading}
              empty="No parties yet"
              rows={parties}
              keyPaths={["abbreviation", "name"]}
              fields={MODELS.DefineParty.fields}
              onEdit={(row) =>
                setPartyModel(pickKeyPaths(row, ["abbreviation", "name"]))
              }
            />
            <KvcField
              model={partyModel}
              setModel={setPartyModel}
              fieldName="abbreviation"
              field={MODELS.DefineParty.fields.abbreviation}
              required
            />
            <KvcField
              model={partyModel}
              setModel={setPartyModel}
              fieldName="name"
              field={MODELS.DefineParty.fields.name}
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
            <DataTable
              loading={unitsQ.loading}
              empty="No units yet"
              rows={units}
              keyPaths={UNIT_PATHS}
              fields={MODELS.DefineReportingUnit.fields}
              onEdit={(row) =>
                setUnitModel(
                  pickKeyPaths(row, [
                    "Type",
                    {
                      key: "name",
                      path: "Name.Text.@0.Value",
                      fallback: (u) => u.name || u.Number || u.id,
                    },
                  ]),
                )
              }
            />
            <KvcField
              model={unitModel}
              setModel={setUnitModel}
              fieldName="Type"
              field={MODELS.DefineReportingUnit.fields.Type}
            />
            <KvcField
              model={unitModel}
              setModel={setUnitModel}
              fieldName="name"
              field={MODELS.DefineReportingUnit.fields.name}
              required
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Queue unit
            </button>
          </form>
          <form onSubmit={onDefineContest} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
            <h2 className="text-lg font-medium">Add contest</h2>
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="name"
              field={{
                ...MODELS.DefineContest.fields.name,
                placeholder:
                  contestModel.kind === "candidate_office"
                    ? "Mayor"
                    : "measure title, or blank for a poem line",
              }}
              action={
                contestModel.kind !== "candidate_office" ? (
                  <button
                    type="button"
                    className="shrink-0 rounded-md bg-slate-800 px-3 py-2 text-xs text-slate-200"
                    onClick={async () => {
                      try {
                        const body = await getQuery("NextMeasureLine", {}, actor);
                        setContestModel((m) => ({ ...m, name: body.name }));
                      } catch (e) {
                        note(e.message);
                      }
                    }}
                  >
                    Poem line
                  </button>
                ) : null
              }
            />
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="kind"
              field={MODELS.DefineContest.fields.kind}
            />
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="VoteVariation"
              field={MODELS.DefineContest.fields.VoteVariation}
            />
            {contestModel.VoteVariation === "other" && (
              <KvcField
                model={contestModel}
                setModel={setContestModel}
                fieldName="OtherVoteVariation"
                field={MODELS.DefineContest.fields.OtherVoteVariation}
              />
            )}
            <div className="grid grid-cols-2 gap-2">
              <KvcField
                model={contestModel}
                setModel={setContestModel}
                fieldName="vote_for"
                field={MODELS.DefineContest.fields.vote_for}
              />
              <KvcField
                model={contestModel}
                setModel={setContestModel}
                fieldName="NumberElected"
                field={MODELS.DefineContest.fields.NumberElected}
              />
              <KvcField
                model={contestModel}
                setModel={setContestModel}
                fieldName="NumberRunoff"
                field={MODELS.DefineContest.fields.NumberRunoff}
              />
              <KvcField
                model={contestModel}
                setModel={setContestModel}
                fieldName="SequenceOrder"
                field={MODELS.DefineContest.fields.SequenceOrder}
              />
            </div>
            <RelationPopup
              actor={actor}
              field={MODELS.DefineContest.fields.ElectionDistrictId}
              requests={[{ name: "ListReportingUnits" }]}
              extractRows={(data) =>
                (data.ListReportingUnits?.items || []).filter((u) => u.valid !== false)
              }
              rows={draftUnits.map((u) => ({
                ...u,
                Name: u.Name || { Text: [{ Value: u.name }] },
              }))}
              keyPaths={UNIT_PATHS}
              fields={MODELS.DefineReportingUnit.fields}
              value={contestModel.ElectionDistrictId}
              onChange={(id) =>
                setContestModel((m) => ({ ...m, ElectionDistrictId: id }))
              }
              pickLabel="Choose reporting unit"
              empty="No reporting units"
            />
            <RelationPopup
              actor={actor}
              field={MODELS.DefineContest.fields.PrimaryPartyIds}
              requests={[{ name: "ListParties" }]}
              extractRows={(data) =>
                (data.ListParties?.parties || []).filter((p) => p.valid !== false)
              }
              rows={draftParties.map((p) => ({ ...p, id: p.abbreviation }))}
              keyPaths={PARTY_PATHS}
              fields={MODELS.DefineParty.fields}
              idKey="abbreviation"
              value={contestModel.PrimaryPartyIds}
              onChange={(id) =>
                setContestModel((m) => ({ ...m, PrimaryPartyIds: id }))
              }
              pickLabel="Choose party"
              empty="No parties"
            />
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="HasRotation"
              field={MODELS.DefineContest.fields.HasRotation}
            />
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="group"
              field={MODELS.DefineContest.fields.group}
            />
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="write_in"
              field={MODELS.DefineContest.fields.write_in}
            />
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="break_before"
              field={MODELS.DefineContest.fields.break_before}
            />
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="keep_together"
              field={MODELS.DefineContest.fields.keep_together}
            />
            <KvcField
              model={contestModel}
              setModel={setContestModel}
              fieldName="divider_after"
              field={MODELS.DefineContest.fields.divider_after}
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Queue contest
            </button>
          </form>
          <form onSubmit={onDefineOption} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
            <h2 className="text-lg font-medium">Add option</h2>
            <RelationPopup
              actor={actor}
              field={MODELS.DefineOption.fields.contest_id}
              requests={[{ name: "ListContests" }]}
              extractRows={(data) => data.ListContests?.contests || []}
              rows={draftContests.map((c) => ({
                id: `draft:${c.key}`,
                kind: c.body.kind,
                name: c.body.name || "(untitled)",
              }))}
              keyPaths={CONTEST_PATHS}
              value={optionModel.contest_id}
              onChange={(id) =>
                setOptionModel((m) => ({ ...m, contest_id: id }))
              }
              pickLabel="Choose contest"
              empty="No contests"
              allowClear={false}
            />
            <KvcField
              model={optionModel}
              setModel={setOptionModel}
              fieldName="name"
              field={MODELS.DefineOption.fields.name}
              action={
                <button
                  type="button"
                  className="shrink-0 rounded-md bg-slate-800 px-3 py-2 text-xs text-slate-200"
                  onClick={async () => {
                    try {
                      const body = await getQuery("NextCloneName", {}, actor);
                      setOptionModel((m) => ({ ...m, name: body.name }));
                    } catch (e) {
                      note(e.message);
                    }
                  }}
                >
                  Clone name
                </button>
              }
            />
            <RelationPopup
              actor={actor}
              field={MODELS.DefineOption.fields.party_id}
              requests={[{ name: "ListParties" }]}
              extractRows={(data) =>
                (data.ListParties?.parties || []).filter((p) => p.valid !== false)
              }
              rows={draftParties.map((p) => ({ ...p, id: p.abbreviation }))}
              keyPaths={PARTY_PATHS}
              fields={MODELS.DefineParty.fields}
              idKey="abbreviation"
              value={optionModel.party_id}
              onChange={(id) =>
                setOptionModel((m) => ({ ...m, party_id: id }))
              }
              pickLabel="Choose party"
              empty="No parties"
            />
            <KvcField
              model={optionModel}
              setModel={setOptionModel}
              fieldName="sequence"
              field={MODELS.DefineOption.fields.sequence}
            />
            <KvcField
              model={optionModel}
              setModel={setOptionModel}
              fieldName="CandidatePreElectionStatus"
              field={MODELS.DefineOption.fields.CandidatePreElectionStatus}
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
              Queue option
            </button>
          </form>
        </div>
      </div>
    </OfficialShell>
  );
}
