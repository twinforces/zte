import { useState } from "react";
import { labChrome } from "./labChrome.js";
import { getQuery, postCommand } from "./officialApi.js";
import { useQuery } from "grumpy-react";
import { RelationPopup, VerticalTable } from "grumpy-react/ui";
import OfficialShell from "./OfficialShell.jsx";
import PendingInbox from "./PendingInbox.jsx";
import { MODELS } from "./kvc/clerkModels.js";
import { precinctRowsFromQueryData } from "./precinctUnits.js";
import {
  ASSERTION,
  BALLOT_RECEIPT,
  CLASSIFICATION_TYPES,
  HELPER_TYPES,
  REQUEST_FORMS,
  REQUEST_METHODS,
  REQUEST_TYPES,
  SIGNATURE_SOURCES,
  SIGNATURE_TYPES,
  VOTER_ID_TYPES,
  VOTER_STATUS,
  GEOCODE_STATUS,
  colocatorKey,
  emptyVriForm,
  formFromRecord,
  registerBody,
} from "./vriForm.js";

const inp = "w-full rounded-md bg-slate-950 px-3 py-2 text-sm ring-1 ring-slate-700";

const RECORD_PATHS = [
  { key: "given_name", title: "given name" },
  { key: "family_name", title: "family name" },
  { key: "precinct_id", title: "precinct" },
  {
    key: "residence",
    title: "residence",
    fallback: (r) => {
      const a = r.Voter?.ResidenceAddress;
      if (!a) return "";
      return `${a.CompleteAddressNumber || ""} ${a.CompleteStreetName || ""}`.trim();
    },
  },
  {
    key: "status",
    path: "VoterStatus",
    title: "status",
    fallback: (r) => (r.valid === false ? "removed" : r.VoterStatus || "active"),
  },
];

function Field({ label, children }) {
  return (
    <label className="block text-sm text-slate-300">
      <span className="mb-1 block text-slate-400">{label}</span>
      {children}
    </label>
  );
}

export default function RegisterDesk({ actor, setActor, log, note }) {
  const [form, setForm] = useState(emptyVriForm);
  const [recordId, setRecordId] = useState("");
  const [reason, setReason] = useState("moved");
  const [cutoff, setCutoff] = useState("2026-12-16T00:00:00Z");
  const [lookupId, setLookupId] = useState("");
  const [record, setRecord] = useState(null);
  const [mirrorPrecinct, setMirrorPrecinct] = useState("");
  const [mirror, setMirror] = useState(null);

  const patch = (partial) => setForm((prev) => ({ ...prev, ...partial }));

  const pendingQ = useQuery("ListPendingProposals", {}, actor);
  const partiesQ = useQuery("ListParties", {}, actor);
  const pending = pendingQ.data?.proposals || [];
  const parties = (partiesQ.data?.parties || []).filter((p) => p.valid !== false);

  function refreshPending() {
    pendingQ.refetch();
  }

  async function onEndorse(pid) {
    try {
      const r = await postCommand("EndorsePending", actor, { proposal_id: pid });
      note(`${r.status} ${pid} (${r.signatures}/${r.m})`);
      await refreshPending();
    } catch (e) {
      note(e.message);
    }
  }

  async function onRegister(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("RegisterVoter", actor, registerBody(form));
      note(`pending ${r.proposal_id} (${r.signatures}/${r.m})`);
      await refreshPending();
    } catch (e) {
      note(e.message);
    }
  }

  async function onSoftDelete(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("SoftDeleteVoter", actor, {
        record_id: recordId,
        reason,
      });
      note(`pending ${r.proposal_id} (${r.signatures}/${r.m})`);
      await refreshPending();
    } catch (e) {
      note(e.message);
    }
  }

  async function onCorrect(ev) {
    ev.preventDefault();
    if (!recordId) {
      note("Look up a record first. Correction is a new line, not an in-place edit.");
      return;
    }
    try {
      const gone = await postCommand("SoftDeleteVoter", actor, {
        record_id: recordId,
        reason: reason || "correction",
      });
      const next = await postCommand("RegisterVoter", actor, registerBody(form));
      note(
        `correction pending remove ${gone.proposal_id} and add ${next.proposal_id}`,
      );
      await refreshPending();
    } catch (e) {
      note(e.message);
    }
  }

  async function onCutoff(ev) {
    ev.preventDefault();
    try {
      const r = await postCommand("PublishRollCutoff", actor, { cutoff_at: cutoff });
      note(`cutoff published tx=${r.ledger_tx_id}`);
    } catch (e) {
      note(e.message);
    }
  }

  async function loadRecord(id) {
    const target = String(id || "").trim();
    if (!target) {
      setRecord(null);
      setRecordId("");
      return;
    }
    try {
      const rec = await getQuery("OfficialVoterRecord", { id: target }, actor);
      setRecord(rec);
      setRecordId(target);
      setLookupId(target);
      setForm(formFromRecord(rec));
    } catch (e) {
      setRecord(null);
      note(e.message);
    }
  }

  async function onMirror(ev) {
    ev.preventDefault();
    try {
      setMirror(await getQuery("PrecinctMirror", { precinct_id: mirrorPrecinct }, actor));
    } catch (e) {
      setMirror(null);
      note(e.message);
    }
  }

  return (
    <OfficialShell desk="register" title="Registration desk" actor={actor} setActor={setActor} log={log}>
      <PendingInbox
        pending={pending}
        actor={actor}
        onRefresh={refreshPending}
        onEndorse={onEndorse}
      />

      <form onSubmit={onRegister} className="space-y-6">
        <p className="text-sm text-slate-400">
          Voter Records Interchange (NIST SP 1500-102). Remaining toxic roll
          mutations stay pending until EndorsementPolicy m of n. There is no in-place
          edit command. Correction is one Propose correction: remove this line and
          add the form as a new line. The old row stays in the book.
        </p>

        <fieldset className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <legend className="px-1 text-lg font-medium">Find and correct</legend>
          <p className="text-sm text-slate-400">
            Pick a live row. The add form fills. Edit it, then Propose correction.
          </p>
          <RelationPopup
            actor={actor}
            field={{ request: "ListVoters", label: "existing record" }}
            value={recordId}
            onChange={(id) => {
              void loadRecord(id);
            }}
            pickLabel="Find voter"
            empty="No voter records"
            allowClear
          />
          <div className="flex flex-wrap gap-2">
            <input
              className={inp}
              placeholder="or paste record id"
              value={lookupId}
              onChange={(e) => setLookupId(e.target.value)}
            />
            <button
              type="button"
              className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white"
              onClick={() => void loadRecord(lookupId)}
            >
              Lookup
            </button>
          </div>
          {record && labChrome() && (
            <pre className="overflow-x-auto text-xs text-slate-300">
              {JSON.stringify(record, null, 2)}
            </pre>
          )}
          {record && !labChrome() && (
            <VerticalTable object={record} keyPaths={RECORD_PATHS} empty="No record" />
          )}
          {recordId ? (
            <p className="text-sm text-amber-200">
              Correcting {recordId}. Propose correction queues removal plus a new
              RegisterVoter.
            </p>
          ) : null}
        </fieldset>

        <fieldset className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <legend className="px-1 text-lg font-medium">Name</legend>
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="Prefix">
              <input className={inp} value={form.prefix} onChange={(e) => patch({ prefix: e.target.value })} />
            </Field>
            <Field label="Given / first">
              <input className={inp} required value={form.given} onChange={(e) => patch({ given: e.target.value })} />
            </Field>
            <Field label="Middle">
              <input className={inp} value={form.middle} onChange={(e) => patch({ middle: e.target.value })} />
            </Field>
            <Field label="Family / last">
              <input className={inp} required value={form.family} onChange={(e) => patch({ family: e.target.value })} />
            </Field>
            <Field label="Suffix">
              <input className={inp} value={form.suffix} onChange={(e) => patch({ suffix: e.target.value })} />
            </Field>
            <Field label="Full name">
              <input className={inp} value={form.fullName} onChange={(e) => patch({ fullName: e.target.value })} />
            </Field>
            <Field label="Previous first">
              <input className={inp} value={form.previousFirst} onChange={(e) => patch({ previousFirst: e.target.value })} />
            </Field>
            <Field label="Previous last">
              <input className={inp} value={form.previousLast} onChange={(e) => patch({ previousLast: e.target.value })} />
            </Field>
            <div className="md:col-span-3">
              <RelationPopup
                actor={actor}
                field={MODELS.RegisterVoter.fields.precinct_id}
                extractRows={precinctRowsFromQueryData}
                value={form.precinct}
                onChange={(id) => patch({ precinct: id })}
                pickLabel="Choose precinct"
                empty="No precincts yet"
                allowClear={false}
              />
            </div>
          </div>
        </fieldset>

        <fieldset className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <legend className="px-1 text-lg font-medium">Residence address</legend>
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="Number">
              <input className={inp} value={form.streetNumber} onChange={(e) => patch({ streetNumber: e.target.value })} />
            </Field>
            <Field label="Street">
              <input className={inp} value={form.streetName} onChange={(e) => patch({ streetName: e.target.value })} />
            </Field>
            <Field label="City / place">
              <input className={inp} value={form.city} onChange={(e) => patch({ city: e.target.value })} />
            </Field>
            <Field label="State">
              <input className={inp} value={form.state} onChange={(e) => patch({ state: e.target.value })} />
            </Field>
            <Field label="ZIP">
              <input className={inp} value={form.zip} onChange={(e) => patch({ zip: e.target.value })} />
            </Field>
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-300">
            <input
              type="checkbox"
              checked={form.mailingSame}
              onChange={(e) => patch({ mailingSame: e.target.checked })}
            />
            Residence is mailing address
          </label>
          {!form.mailingSame && (
            <div className="grid gap-3 md:grid-cols-3">
              <Field label="Mail number">
                <input className={inp} value={form.mailStreetNumber} onChange={(e) => patch({ mailStreetNumber: e.target.value })} />
              </Field>
              <Field label="Mail street">
                <input className={inp} value={form.mailStreetName} onChange={(e) => patch({ mailStreetName: e.target.value })} />
              </Field>
              <Field label="Mail city">
                <input className={inp} value={form.mailCity} onChange={(e) => patch({ mailCity: e.target.value })} />
              </Field>
              <Field label="Mail state">
                <input className={inp} value={form.mailState} onChange={(e) => patch({ mailState: e.target.value })} />
              </Field>
              <Field label="Mail ZIP">
                <input className={inp} value={form.mailZip} onChange={(e) => patch({ mailZip: e.target.value })} />
              </Field>
            </div>
          )}
          <p className="text-xs text-slate-500">Previous residence</p>
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="Previous number">
              <input className={inp} value={form.prevStreetNumber} onChange={(e) => patch({ prevStreetNumber: e.target.value })} />
            </Field>
            <Field label="Previous street">
              <input className={inp} value={form.prevStreetName} onChange={(e) => patch({ prevStreetName: e.target.value })} />
            </Field>
            <Field label="Previous city">
              <input className={inp} value={form.prevCity} onChange={(e) => patch({ prevCity: e.target.value })} />
            </Field>
            <Field label="Previous state">
              <input className={inp} value={form.prevState} onChange={(e) => patch({ prevState: e.target.value })} />
            </Field>
            <Field label="Previous ZIP">
              <input className={inp} value={form.prevZip} onChange={(e) => patch({ prevZip: e.target.value })} />
            </Field>
            <Field label="Latitude">
              <input
                className={inp}
                inputMode="decimal"
                placeholder="44.0496"
                value={form.latitude}
                onChange={(e) => patch({ latitude: e.target.value })}
              />
            </Field>
            <Field label="Longitude">
              <input
                className={inp}
                inputMode="decimal"
                placeholder="-123.1050"
                value={form.longitude}
                onChange={(e) => patch({ longitude: e.target.value })}
              />
            </Field>
            <Field label="Geocode status">
              <select
                className={inp}
                value={form.geocodeStatus}
                onChange={(e) => patch({ geocodeStatus: e.target.value })}
              >
                {GEOCODE_STATUS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
            <p className="md:col-span-3 text-xs text-slate-500">
              Colocator {colocatorKey(form.latitude, form.longitude) || "(needs lat/long)"} ·
              round 0.0001° is the same building. Fail stays bad until a clerk reaches out.
            </p>
          </div>
        </fieldset>

        <fieldset className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <legend className="px-1 text-lg font-medium">Person</legend>
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="Date of birth">
              <input className={inp} type="date" value={form.dob} onChange={(e) => patch({ dob: e.target.value })} />
            </Field>
            <Field label="Gender">
              <input className={inp} value={form.gender} onChange={(e) => patch({ gender: e.target.value })} />
            </Field>
            <Field label="Ethnicity">
              <input className={inp} value={form.ethnicity} onChange={(e) => patch({ ethnicity: e.target.value })} />
            </Field>
            <Field label="Party">
              <select
                className={inp}
                value={form.partyAbbreviation || form.party}
                onChange={(e) => {
                  const abbr = e.target.value;
                  const hit = parties.find((p) => p.abbreviation === abbr || p.name === abbr);
                  patch({
                    partyAbbreviation: hit ? hit.abbreviation : "",
                    party: hit ? hit.name : abbr,
                  });
                }}
              >
                <option value="">unset</option>
                {parties.map((p) => (
                  <option key={p.id} value={p.abbreviation}>
                    {p.abbreviation} · {p.name}
                  </option>
                ))}
                {form.party &&
                  !parties.some(
                    (p) => p.abbreviation === form.partyAbbreviation || p.name === form.party,
                  ) && <option value={form.partyAbbreviation || form.party}>{form.party}</option>}
              </select>
            </Field>
            <Field label="Email">
              <input className={inp} type="email" value={form.email} onChange={(e) => patch({ email: e.target.value })} />
            </Field>
            <Field label="Phone">
              <input className={inp} value={form.phone} onChange={(e) => patch({ phone: e.target.value })} />
            </Field>
            <Field label="Other contact">
              <input className={inp} value={form.otherContact} onChange={(e) => patch({ otherContact: e.target.value })} />
            </Field>
          </div>
        </fieldset>

        <fieldset className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <legend className="px-1 text-lg font-medium">Voter identification</legend>
          {(form.ids || []).map((row, i) => (
            <div key={i} className="grid gap-3 md:grid-cols-3">
              <Field label="Id type">
                <select
                  className={inp}
                  value={row.type}
                  onChange={(e) => {
                    const ids = form.ids.slice();
                    ids[i] = { ...ids[i], type: e.target.value };
                    patch({ ids });
                  }}
                >
                  {VOTER_ID_TYPES.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Id value">
                <input
                  className={inp}
                  value={row.value}
                  onChange={(e) => {
                    const ids = form.ids.slice();
                    ids[i] = { ...ids[i], value: e.target.value };
                    patch({ ids });
                  }}
                />
              </Field>
              <label className="flex items-end gap-2 pb-2 text-sm text-slate-300">
                <input
                  type="checkbox"
                  checked={row.attestNoSuchId}
                  onChange={(e) => {
                    const ids = form.ids.slice();
                    ids[i] = { ...ids[i], attestNoSuchId: e.target.checked };
                    patch({ ids });
                  }}
                />
                Attest no such id
              </label>
            </div>
          ))}
          <button
            type="button"
            className="text-xs text-emerald-400"
            onClick={() =>
              patch({
                ids: [...form.ids, { type: "other", value: "", attestNoSuchId: false }],
              })
            }
          >
            Add another id
          </button>
        </fieldset>

        <fieldset className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <legend className="px-1 text-lg font-medium">Classifications</legend>
          <div className="grid gap-3 md:grid-cols-2">
            {CLASSIFICATION_TYPES.map((t) => (
              <Field key={t} label={t}>
                <select
                  className={inp}
                  value={form.classifications[t] || ""}
                  onChange={(e) =>
                    patch({
                      classifications: { ...form.classifications, [t]: e.target.value },
                    })
                  }
                >
                  {ASSERTION.map((a) => (
                    <option key={a || "blank"} value={a}>
                      {a || "unset"}
                    </option>
                  ))}
                </select>
              </Field>
            ))}
          </div>
        </fieldset>

        <fieldset className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <legend className="px-1 text-lg font-medium">Record and geography</legend>
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="Voter status">
              <select className={inp} value={form.voterStatus} onChange={(e) => patch({ voterStatus: e.target.value })}>
                {VOTER_STATUS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Other status">
              <input className={inp} value={form.otherStatus} onChange={(e) => patch({ otherStatus: e.target.value })} />
            </Field>
            <label className="flex items-end gap-2 pb-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={form.havaIdRequired}
                onChange={(e) => patch({ havaIdRequired: e.target.checked })}
              />
              HAVA id required
            </label>
            <Field label="District">
              <input className={inp} value={form.district} onChange={(e) => patch({ district: e.target.value })} />
            </Field>
            <Field label="Locality">
              <input className={inp} value={form.locality} onChange={(e) => patch({ locality: e.target.value })} />
            </Field>
            <Field label="Polling location">
              <input className={inp} value={form.pollingLocation} onChange={(e) => patch({ pollingLocation: e.target.value })} />
            </Field>
            <Field label="Election administration">
              <input className={inp} value={form.electionAdministration} onChange={(e) => patch({ electionAdministration: e.target.value })} />
            </Field>
            <Field label="Signature source">
              <select className={inp} value={form.signatureSource} onChange={(e) => patch({ signatureSource: e.target.value })}>
                {SIGNATURE_SOURCES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Signature type">
              <select className={inp} value={form.signatureType} onChange={(e) => patch({ signatureType: e.target.value })}>
                {SIGNATURE_TYPES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
          </div>
        </fieldset>

        <fieldset className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <legend className="px-1 text-lg font-medium">Request</legend>
          <div className="grid gap-3 md:grid-cols-3">
            <Field label="Request method">
              <select className={inp} value={form.requestMethod} onChange={(e) => patch({ requestMethod: e.target.value })}>
                {REQUEST_METHODS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Form">
              <select className={inp} value={form.requestForm} onChange={(e) => patch({ requestForm: e.target.value })}>
                {REQUEST_FORMS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Request type">
              <select className={inp} value={form.requestType} onChange={(e) => patch({ requestType: e.target.value })}>
                {REQUEST_TYPES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Language">
              <input className={inp} value={form.selectedLanguage} onChange={(e) => patch({ selectedLanguage: e.target.value })} />
            </Field>
            <Field label="Ballot request">
              <select className={inp} value={form.ballotRequest} onChange={(e) => patch({ ballotRequest: e.target.value })}>
                <option value="none">none</option>
                <option value="permanent">permanent</option>
                <option value="temporal">date range</option>
                <option value="election-based">election-based</option>
              </select>
            </Field>
            <Field label="Ballot receipt">
              <select className={inp} value={form.ballotReceipt} onChange={(e) => patch({ ballotReceipt: e.target.value })}>
                {BALLOT_RECEIPT.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
            {form.ballotRequest === "temporal" && (
              <>
                <Field label="Start">
                  <input className={inp} type="date" value={form.ballotStart} onChange={(e) => patch({ ballotStart: e.target.value })} />
                </Field>
                <Field label="End">
                  <input className={inp} type="date" value={form.ballotEnd} onChange={(e) => patch({ ballotEnd: e.target.value })} />
                </Field>
              </>
            )}
            {form.ballotRequest === "election-based" && (
              <>
                <Field label="Election name">
                  <input className={inp} value={form.electionName} onChange={(e) => patch({ electionName: e.target.value })} />
                </Field>
                <Field label="Election start">
                  <input className={inp} type="date" value={form.electionStart} onChange={(e) => patch({ electionStart: e.target.value })} />
                </Field>
              </>
            )}
            <Field label="Helper">
              <select className={inp} value={form.helperType} onChange={(e) => patch({ helperType: e.target.value })}>
                {HELPER_TYPES.map((s) => (
                  <option key={s || "none"} value={s}>
                    {s || "none"}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Helper name">
              <input className={inp} value={form.helperName} onChange={(e) => patch({ helperName: e.target.value })} />
            </Field>
          </div>
        </fieldset>

        <div className="flex flex-wrap items-end gap-3">
          <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
            Propose add
          </button>
          <button
            type="button"
            disabled={!recordId}
            className="rounded-md bg-slate-100 px-4 py-2 text-sm text-slate-900 disabled:bg-slate-800 disabled:text-slate-500"
            onClick={onCorrect}
          >
            Propose correction
          </button>
          <Field label="Correction / removal reason">
            <input
              className={inp}
              placeholder="moved"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </Field>
        </div>
      </form>

      <section className="grid gap-6 md:grid-cols-2">
        <form onSubmit={onSoftDelete} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Propose removal</h2>
          <input
            className={inp}
            placeholder="record id"
            value={recordId}
            onChange={(e) => setRecordId(e.target.value)}
          />
          <button type="submit" className="rounded-md bg-amber-600 px-4 py-2 text-sm text-white">
            Propose removal
          </button>
        </form>
      </section>

      <section className="grid gap-6 md:grid-cols-2">
        <form onSubmit={onCutoff} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Publish freeze cutoff</h2>
          {labChrome() && (
            <p className="text-sm text-slate-400">
              Legislative date. Software publishes; it does not invent the number of days.
            </p>
          )}
          <input className={inp} value={cutoff} onChange={(e) => setCutoff(e.target.value)} />
          <button type="submit" className="rounded-md bg-slate-100 px-4 py-2 text-sm text-slate-900">
            Publish cutoff
          </button>
        </form>

        <form onSubmit={onMirror} className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-medium">Precinct mirror</h2>
          <RelationPopup
            actor={actor}
            field={MODELS.RegisterVoter.fields.precinct_id}
            extractRows={precinctRowsFromQueryData}
            value={mirrorPrecinct}
            onChange={(id) => setMirrorPrecinct(id)}
            pickLabel="Choose precinct"
            empty="No precincts yet"
            allowClear={false}
          />
          <button type="submit" className="rounded-md bg-emerald-600 px-4 py-2 text-sm text-white">
            Load mirror
          </button>
          {mirror && (
            <p className="text-sm">
              {mirror.voters?.length || 0} rows, cutoff {mirror.cutoff_at || "none"}
            </p>
          )}
        </form>
      </section>
    </OfficialShell>
  );
}
